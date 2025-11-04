#!/usr/bin/env python3
"""
Example analysis script showing how to use collected data

This demonstrates Phase 1 data access patterns that will be used in Phase 2-4
"""
import pandas as pd
import numpy as np
from database import StockMoveDB


def example_basic_queries():
    """Basic database queries"""
    print("\n" + "="*70)
    print("EXAMPLE 1: Basic Queries")
    print("="*70)

    db = StockMoveDB()

    # Get all moves
    all_moves = db.get_all_moves()
    print(f"\nTotal moves in database: {len(all_moves)}")

    if all_moves.empty:
        print("No data yet. Run collect_moves.py first!")
        return

    # Filter by percentage
    huge_moves = db.get_all_moves(min_percent=30)
    print(f"Moves over 30%: {len(huge_moves)}")

    # Show some examples
    print("\nSample moves:")
    print(all_moves[['ticker', 'move_date', 'percent_change', 'sector']].head())


def example_volume_analysis():
    """Analyze volume patterns before major moves"""
    print("\n" + "="*70)
    print("EXAMPLE 2: Volume Pattern Analysis")
    print("="*70)

    db = StockMoveDB()
    moves = db.get_all_moves()

    if moves.empty:
        return

    # Pick first move with history
    for _, move in moves.iterrows():
        history = db.get_move_history(move['id'])
        if not history.empty:
            print(f"\n{move['ticker']} - {move['move_date']} ({move['percent_change']:.1f}%)")

            # Calculate volume metrics
            avg_volume = history['volume'].mean()
            max_volume = history['volume'].max()
            last_5_days = history.tail(5)['volume'].mean()

            print(f"  30-day avg volume: {avg_volume:,.0f}")
            print(f"  Last 5 days avg:   {last_5_days:,.0f}")
            print(f"  Volume ratio:      {last_5_days/avg_volume:.2f}x")

            # Check for unusual volume in last week
            unusual_days = history[history['volume'] > avg_volume * 1.5].tail(7)
            if not unusual_days.empty:
                print(f"  Unusual volume days in last week: {len(unusual_days)}")

            break  # Just show one example


def example_price_patterns():
    """Identify price patterns before moves"""
    print("\n" + "="*70)
    print("EXAMPLE 3: Price Pattern Detection")
    print("="*70)

    db = StockMoveDB()
    moves = db.get_all_moves()

    if moves.empty:
        return

    # Analyze first move with complete history
    for _, move in moves.iterrows():
        history = db.get_move_history(move['id'])
        if len(history) >= 20:  # Need at least 20 days
            print(f"\n{move['ticker']} - {move['move_date']}")

            # Calculate returns
            history = history.sort_values('date')
            history['daily_return'] = history['close_price'].pct_change() * 100

            # Look for patterns
            last_week_return = (history.tail(5)['close_price'].iloc[-1] /
                               history.tail(5)['close_price'].iloc[0] - 1) * 100

            last_month_return = (history['close_price'].iloc[-1] /
                                history['close_price'].iloc[0] - 1) * 100

            print(f"  Last 5 days return:  {last_week_return:+.2f}%")
            print(f"  Full 30-day return:  {last_month_return:+.2f}%")

            # Volatility
            volatility = history['daily_return'].std()
            print(f"  30-day volatility:   {volatility:.2f}%")

            # Trend detection (simple moving average)
            if len(history) >= 10:
                history['sma_10'] = history['close_price'].rolling(window=10).mean()
                last_close = history['close_price'].iloc[-1]
                last_sma = history['sma_10'].iloc[-1]

                if last_close > last_sma:
                    print(f"  Trend: Upward (price above 10-day MA)")
                else:
                    print(f"  Trend: Downward (price below 10-day MA)")

            break


def example_sector_analysis():
    """Analyze which sectors have most major moves"""
    print("\n" + "="*70)
    print("EXAMPLE 4: Sector Analysis")
    print("="*70)

    db = StockMoveDB()
    moves = db.get_all_moves()

    if moves.empty or 'sector' not in moves.columns:
        return

    # Count by sector
    sector_counts = moves['sector'].value_counts()
    print("\nMajor moves by sector:")
    for sector, count in sector_counts.head(10).items():
        avg_move = moves[moves['sector'] == sector]['percent_change'].abs().mean()
        print(f"  {sector:30s}: {count:3d} moves (avg {avg_move:.1f}%)")


def example_finding_outliers():
    """Find interesting outlier moves for deeper investigation"""
    print("\n" + "="*70)
    print("EXAMPLE 5: Finding Interesting Outliers")
    print("="*70)

    db = StockMoveDB()
    moves = db.get_all_moves()

    if moves.empty:
        return

    # Find moves with low pre-move volatility but huge move
    # (These might have hidden catalysts worth investigating)

    interesting = []

    for _, move in moves.head(20).iterrows():  # Sample first 20
        history = db.get_move_history(move['id'])
        if len(history) >= 10:
            # Calculate pre-move volatility
            history = history.sort_values('date')
            history['daily_return'] = history['close_price'].pct_change() * 100
            volatility = history['daily_return'].std()

            # Low volatility but big move = interesting
            if volatility < 3.0 and abs(move['percent_change']) > 25:
                interesting.append({
                    'ticker': move['ticker'],
                    'date': move['move_date'],
                    'move': move['percent_change'],
                    'pre_volatility': volatility
                })

    if interesting:
        print("\nStocks with unusual low volatility before major move:")
        print("(These may have had non-public catalysts)")
        print("\n{:<8} {:<12} {:>10} {:>15}".format("Ticker", "Date", "Move %", "Pre-Vol %"))
        print("-" * 50)
        for item in interesting:
            print("{:<8} {:<12} {:>9.1f}% {:>14.2f}%".format(
                item['ticker'], item['date'], item['move'], item['pre_volatility']))


def main():
    """Run all examples"""
    print("\n" + "="*70)
    print("PHASE 1 DATA ANALYSIS EXAMPLES")
    print("="*70)
    print("\nThese examples show how to access and analyze collected data.")
    print("Run collect_moves.py first to populate the database.")

    example_basic_queries()
    example_volume_analysis()
    example_price_patterns()
    example_sector_analysis()
    example_finding_outliers()

    print("\n" + "="*70)
    print("Next: Use these patterns to build Phase 2 (Context Discovery)")
    print("="*70 + "\n")


if __name__ == '__main__':
    main()
