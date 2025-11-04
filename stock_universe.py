"""
Fetch lists of stocks from various indices
"""
import pandas as pd
import requests
from typing import List, Set
import logging

logger = logging.getLogger(__name__)


class StockUniverse:
    """Manages lists of stocks to scan"""

    @staticmethod
    def get_sp500() -> List[str]:
        """Fetch S&P 500 tickers from Wikipedia"""
        try:
            url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
            tables = pd.read_html(url)
            df = tables[0]
            tickers = df['Symbol'].str.replace('.', '-').tolist()  # Handle BRK.B -> BRK-B
            logger.info(f"Fetched {len(tickers)} S&P 500 tickers")
            return tickers
        except Exception as e:
            logger.error(f"Error fetching S&P 500: {e}")
            return []

    @staticmethod
    def get_nasdaq100() -> List[str]:
        """Fetch NASDAQ 100 tickers from Wikipedia"""
        try:
            url = "https://en.wikipedia.org/wiki/NASDAQ-100"
            tables = pd.read_html(url)
            # The table with tickers is typically the 4th one
            df = tables[4]
            tickers = df['Ticker'].tolist()
            logger.info(f"Fetched {len(tickers)} NASDAQ 100 tickers")
            return tickers
        except Exception as e:
            logger.error(f"Error fetching NASDAQ 100: {e}")
            return []

    @staticmethod
    def get_russell2000() -> List[str]:
        """
        Fetch Russell 2000 tickers
        Note: This is harder to get for free. For now, return empty list.
        User can add their own list or we can use iShares ETF holdings.
        """
        logger.warning("Russell 2000 fetching not implemented yet")
        # TODO: Could scrape from iShares IWM holdings
        return []

    @staticmethod
    def get_all_tickers(include_lists: dict) -> List[str]:
        """
        Get combined list of tickers based on configuration

        Args:
            include_lists: Dict like {"sp500": True, "nasdaq100": True, ...}

        Returns:
            Deduplicated list of tickers
        """
        all_tickers = set()

        if include_lists.get("sp500", False):
            all_tickers.update(StockUniverse.get_sp500())

        if include_lists.get("nasdaq100", False):
            all_tickers.update(StockUniverse.get_nasdaq100())

        if include_lists.get("russell2000", False):
            all_tickers.update(StockUniverse.get_russell2000())

        tickers_list = sorted(list(all_tickers))
        logger.info(f"Total unique tickers: {len(tickers_list)}")
        return tickers_list

    @staticmethod
    def read_custom_list(filepath: str) -> List[str]:
        """Read custom ticker list from a text file (one ticker per line)"""
        try:
            with open(filepath, 'r') as f:
                tickers = [line.strip().upper() for line in f if line.strip()]
            logger.info(f"Read {len(tickers)} tickers from {filepath}")
            return tickers
        except Exception as e:
            logger.error(f"Error reading custom list: {e}")
            return []
