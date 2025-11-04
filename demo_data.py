#!/usr/bin/env python3
"""
Generate demo data for testing the system

This creates synthetic stock moves so you can test the analysis pipeline
without relying on Yahoo Finance API (which has rate limits)
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from database import StockMoveDB


def generate_demo_moves():
    """Generate realistic demo stock moves"""

    # Known stocks with major moves in 2024
    demo_moves = [
        # Big tech moves
        {
            'ticker': 'NVDA',
            'move_date': '2024-02-22',
            'open_price': 694.00,
            'close_price': 785.38,
            'high_price': 790.00,
            'low_price': 690.00,
            'volume': 98765432,
            'percent_change': 31.7,
            'move_type': 'up',
            'market_cap': 1900000000000,
            'sector': 'Technology',
            'industry': 'Semiconductors'
        },
        {
            'ticker': 'SMCI',
            'move_date': '2024-03-01',
            'open_price': 875.00,
            'close_price': 1050.33,
            'high_price': 1065.00,
            'low_price': 870.00,
            'volume': 15234567,
            'percent_change': 20.0,
            'move_type': 'up',
            'market_cap': 58000000000,
            'sector': 'Technology',
            'industry': 'Computer Hardware'
        },
        # Biotech
        {
            'ticker': 'SAVA',
            'move_date': '2024-01-15',
            'open_price': 28.50,
            'close_price': 36.80,
            'high_price': 38.00,
            'low_price': 28.00,
            'volume': 8765432,
            'percent_change': 29.1,
            'move_type': 'up',
            'market_cap': 1200000000,
            'sector': 'Healthcare',
            'industry': 'Biotechnology'
        },
        {
            'ticker': 'AVXL',
            'move_date': '2024-02-10',
            'open_price': 12.40,
            'close_price': 15.80,
            'high_price': 16.20,
            'low_price': 12.30,
            'volume': 5432100,
            'percent_change': 27.4,
            'move_type': 'up',
            'market_cap': 650000000,
            'sector': 'Healthcare',
            'industry': 'Biotechnology'
        },
        # Crypto related
        {
            'ticker': 'COIN',
            'move_date': '2024-03-15',
            'open_price': 165.00,
            'close_price': 210.75,
            'high_price': 215.00,
            'low_price': 163.00,
            'volume': 32100000,
            'percent_change': 27.7,
            'move_type': 'up',
            'market_cap': 48000000000,
            'sector': 'Financial Services',
            'industry': 'Capital Markets'
        },
        # Meme stocks
        {
            'ticker': 'GME',
            'move_date': '2024-05-13',
            'open_price': 18.20,
            'close_price': 23.41,
            'high_price': 24.50,
            'low_price': 18.00,
            'volume': 98000000,
            'percent_change': 28.6,
            'move_type': 'up',
            'market_cap': 9000000000,
            'sector': 'Consumer Cyclical',
            'industry': 'Specialty Retail'
        },
        # Down moves
        {
            'ticker': 'PLUG',
            'move_date': '2024-02-28',
            'open_price': 6.80,
            'close_price': 5.22,
            'high_price': 6.85,
            'low_price': 5.10,
            'volume': 87654321,
            'percent_change': -23.2,
            'move_type': 'down',
            'market_cap': 3100000000,
            'sector': 'Industrials',
            'industry': 'Specialty Industrial Machinery'
        },
        {
            'ticker': 'CVNA',
            'move_date': '2024-01-25',
            'open_price': 58.00,
            'close_price': 42.34,
            'high_price': 59.00,
            'low_price': 41.00,
            'volume': 23456789,
            'percent_change': -27.0,
            'move_type': 'down',
            'market_cap': 8500000000,
            'sector': 'Consumer Cyclical',
            'industry': 'Auto & Truck Dealerships'
        },
    ]

    return demo_moves


def generate_demo_history(ticker: str, move_date: str, move_type: str, days: int = 30):
    """Generate synthetic price history before a move"""

    move_date_obj = datetime.strptime(move_date, '%Y-%m-%d')
    dates = [move_date_obj - timedelta(days=i) for i in range(days, 0, -1)]

    # Start with a base price
    if move_type == 'up':
        base_price = 100.0
        trend = 0.003  # Slight upward trend
        volatility = 0.015  # 1.5% daily volatility
    else:
        base_price = 120.0
        trend = -0.002  # Slight downward trend
        volatility = 0.018  # 1.8% daily volatility

    prices = []
    volumes = []
    current_price = base_price

    for i in range(days):
        # Add trend and random walk
        daily_return = trend + np.random.normal(0, volatility)
        current_price *= (1 + daily_return)

        # Generate OHLC
        high = current_price * (1 + abs(np.random.normal(0, 0.005)))
        low = current_price * (1 - abs(np.random.normal(0, 0.005)))
        open_price = current_price * (1 + np.random.normal(0, 0.003))
        close_price = current_price

        # Volume with occasional spikes
        base_volume = 1000000
        if i >= days - 7 and np.random.random() > 0.6:  # Spikes in last week
            volume = int(base_volume * np.random.uniform(1.5, 3.0))
        else:
            volume = int(base_volume * np.random.uniform(0.8, 1.2))

        prices.append({
            'date': dates[i].strftime('%Y-%m-%d'),
            'open_price': round(open_price, 2),
            'high_price': round(high, 2),
            'low_price': round(low, 2),
            'close_price': round(close_price, 2),
            'volume': volume,
            'days_before_move': days - i
        })

    df = pd.DataFrame(prices)
    df['ticker'] = ticker
    return df


def populate_demo_data():
    """Populate database with demo data"""
    print("\n" + "="*70)
    print("GENERATING DEMO DATA")
    print("="*70)

    db = StockMoveDB()
    moves = generate_demo_moves()

    print(f"\nInserting {len(moves)} demo stock moves...")

    for move in moves:
        # Insert the move
        move_id = db.insert_major_move(move)

        if move_id:
            print(f"  {move['ticker']} - {move['move_date']}: {move['percent_change']:+.1f}%")

            # Generate and insert history
            history = generate_demo_history(
                move['ticker'],
                move['move_date'],
                move['move_type']
            )
            db.insert_pre_move_history(move_id, history)

    stats = db.get_stats()
    print(f"\n{'='*70}")
    print("DEMO DATA GENERATED")
    print('='*70)
    print(f"Total moves:          {stats['total_moves']}")
    print(f"Unique tickers:       {stats['unique_tickers']}")
    print(f"History records:      {stats['total_history_records']}")
    print(f"\nDatabase: {db.db_path}")
    print('='*70 + '\n')
    print("Try running:")
    print("  python analyze_moves.py --summary")
    print("  python analyze_moves.py --top-movers 10")
    print("  python example_analysis.py")
    print()


if __name__ == '__main__':
    populate_demo_data()
