"""
Scan stocks for major single-day price movements
"""
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
from tqdm import tqdm
import time

import config
from database import StockMoveDB

logger = logging.getLogger(__name__)


class MoveScanner:
    """Identifies stocks with major single-day price movements"""

    def __init__(self, db: StockMoveDB):
        self.db = db

    def scan_ticker(self, ticker: str, start_date: datetime, end_date: datetime,
                    threshold: float = config.MOVE_THRESHOLD) -> List[Dict]:
        """
        Scan a single ticker for major price moves

        Args:
            ticker: Stock ticker symbol
            start_date: Start of scan period
            end_date: End of scan period
            threshold: Minimum percentage move to capture

        Returns:
            List of dictionaries containing move information
        """
        moves = []

        try:
            # Download historical data with retry logic
            for attempt in range(config.RETRY_ATTEMPTS):
                try:
                    stock = yf.Ticker(ticker)
                    df = stock.history(start=start_date, end=end_date)

                    if df.empty:
                        logger.debug(f"{ticker}: No data available")
                        return moves

                    break  # Success, exit retry loop
                except Exception as e:
                    if attempt < config.RETRY_ATTEMPTS - 1:
                        wait_time = 2 ** attempt  # Exponential backoff
                        logger.debug(f"{ticker}: Retry {attempt + 1} after {wait_time}s")
                        time.sleep(wait_time)
                    else:
                        raise

            # Calculate daily percentage changes
            df['pct_change'] = ((df['Close'] - df['Open']) / df['Open']) * 100

            # Find days with moves exceeding threshold (both up and down)
            major_moves = df[abs(df['pct_change']) >= threshold]

            # Get stock metadata (with error handling)
            sector = None
            industry = None
            market_cap = None
            try:
                info = stock.info
                if info:
                    sector = info.get('sector', None)
                    industry = info.get('industry', None)
                    market_cap = info.get('marketCap', None)
            except Exception as meta_error:
                logger.debug(f"{ticker}: Could not fetch metadata - {meta_error}")

            for date, row in major_moves.iterrows():
                move_data = {
                    'ticker': ticker,
                    'move_date': date.strftime('%Y-%m-%d'),
                    'open_price': float(row['Open']),
                    'close_price': float(row['Close']),
                    'high_price': float(row['High']),
                    'low_price': float(row['Low']),
                    'volume': int(row['Volume']),
                    'percent_change': float(row['pct_change']),
                    'move_type': 'up' if row['pct_change'] > 0 else 'down',
                    'market_cap': market_cap,
                    'sector': sector,
                    'industry': industry
                }
                moves.append(move_data)

            if moves:
                logger.info(f"{ticker}: Found {len(moves)} major moves")

        except Exception as e:
            logger.error(f"{ticker}: Error scanning - {e}")

        return moves

    def scan_tickers(self, tickers: List[str], start_date: datetime, end_date: datetime,
                     threshold: float = config.MOVE_THRESHOLD) -> int:
        """
        Scan multiple tickers and save results to database

        Args:
            tickers: List of ticker symbols
            start_date: Start of scan period
            end_date: End of scan period
            threshold: Minimum percentage move

        Returns:
            Number of moves found
        """
        total_moves = 0

        logger.info(f"Scanning {len(tickers)} tickers from {start_date.date()} to {end_date.date()}")
        logger.info(f"Looking for moves >= {threshold}%")

        for ticker in tqdm(tickers, desc="Scanning stocks"):
            moves = self.scan_ticker(ticker, start_date, end_date, threshold)

            # Save each move to database
            for move in moves:
                # Check if already exists
                if not self.db.ticker_exists(move['ticker'], move['move_date']):
                    move_id = self.db.insert_major_move(move)
                    if move_id:
                        total_moves += 1
                        logger.debug(f"Saved move: {move['ticker']} on {move['move_date']}")

            # Be nice to the API
            time.sleep(0.1)

        logger.info(f"Scan complete. Found {total_moves} new major moves")
        return total_moves

    def get_pre_move_data(self, ticker: str, move_date: datetime,
                          days_before: int = config.PRE_MOVE_DAYS) -> Optional[pd.DataFrame]:
        """
        Get price history for N days before a major move

        Args:
            ticker: Stock ticker
            move_date: Date of the major move
            days_before: Number of days of history to collect

        Returns:
            DataFrame with price history
        """
        try:
            # Add buffer days to account for weekends/holidays
            start_date = move_date - timedelta(days=days_before + 10)
            end_date = move_date - timedelta(days=1)  # Day before the move

            stock = yf.Ticker(ticker)
            df = stock.history(start=start_date, end=end_date)

            if df.empty:
                logger.warning(f"{ticker}: No pre-move data available")
                return None

            # Take the last N trading days
            df = df.tail(days_before)

            # Calculate days before move
            df['days_before_move'] = range(len(df), 0, -1)

            # Prepare for database insertion
            history_df = pd.DataFrame({
                'ticker': ticker,
                'date': df.index.strftime('%Y-%m-%d'),
                'open_price': df['Open'].values,
                'high_price': df['High'].values,
                'low_price': df['Low'].values,
                'close_price': df['Close'].values,
                'volume': df['Volume'].values.astype(int),
                'days_before_move': df['days_before_move'].values
            })

            return history_df

        except Exception as e:
            logger.error(f"{ticker}: Error getting pre-move data - {e}")
            return None

    def collect_pre_move_history(self, limit: Optional[int] = None):
        """
        Collect pre-move price history for all major moves in database

        Args:
            limit: Optional limit on number of moves to process
        """
        # Get all moves that don't have history yet
        moves_df = self.db.get_all_moves()

        if moves_df.empty:
            logger.info("No moves found in database")
            return

        logger.info(f"Collecting pre-move history for {len(moves_df)} moves")

        if limit:
            moves_df = moves_df.head(limit)
            logger.info(f"Limited to {limit} moves")

        collected = 0
        for _, move in tqdm(moves_df.iterrows(), total=len(moves_df), desc="Collecting history"):
            move_id = move['id']
            ticker = move['ticker']
            move_date = datetime.strptime(move['move_date'], '%Y-%m-%d')

            # Check if we already have history for this move
            existing_history = self.db.get_move_history(move_id)
            if not existing_history.empty:
                logger.debug(f"History already exists for {ticker} on {move['move_date']}")
                continue

            # Get pre-move data
            history_df = self.get_pre_move_data(ticker, move_date)

            if history_df is not None and not history_df.empty:
                self.db.insert_pre_move_history(move_id, history_df)
                collected += 1
                logger.debug(f"Collected {len(history_df)} days for {ticker}")

            time.sleep(0.1)  # Rate limiting

        logger.info(f"Collected history for {collected} moves")
