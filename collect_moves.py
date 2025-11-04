#!/usr/bin/env python3
"""
Main script to collect major stock price movements

Usage:
    python collect_moves.py              # Run with default config
    python collect_moves.py --threshold 15  # Custom threshold
    python collect_moves.py --days 180   # Custom lookback period
"""
import argparse
import logging
from datetime import datetime, timedelta
import sys

import config
from database import StockMoveDB
from stock_universe import StockUniverse
from move_scanner import MoveScanner


def setup_logging(log_level: str = config.LOG_LEVEL):
    """Configure logging"""
    # Create data directory if needed
    import os
    os.makedirs('data', exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(config.LOG_FILE),
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    parser = argparse.ArgumentParser(description='Collect major stock price movements')
    parser.add_argument('--threshold', type=float, default=config.MOVE_THRESHOLD,
                        help=f'Minimum percentage move (default: {config.MOVE_THRESHOLD})')
    parser.add_argument('--days', type=int, default=config.LOOKBACK_DAYS,
                        help=f'Days to look back (default: {config.LOOKBACK_DAYS})')
    parser.add_argument('--pre-move-days', type=int, default=config.PRE_MOVE_DAYS,
                        help=f'Days of history before move (default: {config.PRE_MOVE_DAYS})')
    parser.add_argument('--sp500', action='store_true', help='Include S&P 500')
    parser.add_argument('--nasdaq100', action='store_true', help='Include NASDAQ 100')
    parser.add_argument('--custom-list', type=str, help='Path to custom ticker list file')
    parser.add_argument('--skip-scan', action='store_true', help='Skip scanning, only collect history')
    parser.add_argument('--skip-history', action='store_true', help='Skip history collection')
    parser.add_argument('--stats', action='store_true', help='Show database statistics and exit')

    args = parser.parse_args()

    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("Stock Move Data Collection System - Phase 1")
    logger.info("=" * 60)

    # Initialize database
    db = StockMoveDB()

    # Show stats if requested
    if args.stats:
        stats = db.get_stats()
        print("\n" + "=" * 60)
        print("DATABASE STATISTICS")
        print("=" * 60)
        print(f"Total major moves:        {stats['total_moves']}")
        print(f"Unique tickers:           {stats['unique_tickers']}")
        print(f"Average % change:         {stats['avg_percent_change']:.2f}%")
        print(f"Largest up move:          {stats['max_percent_change']:.2f}%")
        print(f"Largest down move:        {stats['min_percent_change']:.2f}%")
        print(f"History records:          {stats['total_history_records']}")
        print("=" * 60 + "\n")
        return

    scanner = MoveScanner(db)

    # Step 1: Scan for major moves (unless skipped)
    if not args.skip_scan:
        # Get list of tickers to scan
        if args.custom_list:
            tickers = StockUniverse.read_custom_list(args.custom_list)
        else:
            # Use config or command-line args
            stock_lists = config.STOCK_LISTS.copy()
            if args.sp500:
                stock_lists['sp500'] = True
            if args.nasdaq100:
                stock_lists['nasdaq100'] = True

            tickers = StockUniverse.get_all_tickers(stock_lists)

        if not tickers:
            logger.error("No tickers to scan. Check configuration or custom list.")
            return

        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=args.days)

        logger.info(f"Scanning {len(tickers)} tickers")
        logger.info(f"Date range: {start_date.date()} to {end_date.date()}")
        logger.info(f"Move threshold: {args.threshold}%")

        # Scan for moves
        moves_found = scanner.scan_tickers(tickers, start_date, end_date, args.threshold)

        logger.info(f"Scanning complete: {moves_found} new moves found")

    # Step 2: Collect pre-move history (unless skipped)
    if not args.skip_history:
        logger.info(f"Collecting {args.pre_move_days} days of pre-move history")
        scanner.collect_pre_move_history()

    # Show final stats
    stats = db.get_stats()
    print("\n" + "=" * 60)
    print("COLLECTION COMPLETE")
    print("=" * 60)
    print(f"Total major moves:        {stats['total_moves']}")
    print(f"Unique tickers:           {stats['unique_tickers']}")
    print(f"History records:          {stats['total_history_records']}")
    print(f"\nDatabase location: {config.DB_PATH}")
    print(f"Log file: {config.LOG_FILE}")
    print("=" * 60 + "\n")


if __name__ == '__main__':
    main()
