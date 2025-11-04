#!/usr/bin/env python3
"""
Analyze collected stock move data

Usage:
    python analyze_moves.py --summary          # Show summary statistics
    python analyze_moves.py --top-movers 10    # Show top 10 biggest moves
    python analyze_moves.py --ticker AAPL      # Analyze specific ticker
    python analyze_moves.py --export moves.csv # Export to CSV
"""
import argparse
import pandas as pd
from database import StockMoveDB
import config


def show_summary(db: StockMoveDB):
    """Display summary statistics"""
    stats = db.get_stats()
    moves_df = db.get_all_moves()

    print("\n" + "=" * 70)
    print("STOCK MOVE ANALYSIS SUMMARY")
    print("=" * 70)
    print(f"Total major moves:              {stats['total_moves']}")
    print(f"Unique tickers:                 {stats['unique_tickers']}")
    print(f"Average % change:               {stats['avg_percent_change']:.2f}%")
    print(f"Largest up move:                {stats['max_percent_change']:.2f}%")
    print(f"Largest down move:              {stats['min_percent_change']:.2f}%")
    print(f"History records collected:      {stats['total_history_records']}")

    if not moves_df.empty:
        print(f"\nUp moves (>{config.MOVE_THRESHOLD}%):      {len(moves_df[moves_df['percent_change'] > 0])}")
        print(f"Down moves (<-{config.MOVE_THRESHOLD}%):    {len(moves_df[moves_df['percent_change'] < 0])}")

        # Sector breakdown
        if 'sector' in moves_df.columns:
            print("\nMoves by sector:")
            sector_counts = moves_df['sector'].value_counts().head(10)
            for sector, count in sector_counts.items():
                print(f"  {sector}: {count}")

        # Recent moves
        print("\nMost recent moves:")
        recent = moves_df.sort_values('move_date', ascending=False).head(5)
        for _, row in recent.iterrows():
            print(f"  {row['ticker']:6s} {row['move_date']}  {row['percent_change']:+7.2f}%")

    print("=" * 70 + "\n")


def show_top_movers(db: StockMoveDB, limit: int = 10):
    """Display top biggest moves"""
    moves_df = db.get_all_moves()

    if moves_df.empty:
        print("No moves found in database")
        return

    # Sort by absolute percent change
    moves_df['abs_change'] = abs(moves_df['percent_change'])
    top_moves = moves_df.sort_values('abs_change', ascending=False).head(limit)

    print(f"\n{'='*80}")
    print(f"TOP {limit} BIGGEST MOVES")
    print('='*80)
    print(f"{'Ticker':<8} {'Date':<12} {'Change':>10} {'Volume':>15} {'Sector':<20}")
    print('-'*80)

    for _, row in top_moves.iterrows():
        ticker = row['ticker']
        date = row['move_date']
        pct = row['percent_change']
        volume = row['volume']
        sector = row.get('sector', 'Unknown')[:20]
        print(f"{ticker:<8} {date:<12} {pct:>9.2f}% {volume:>15,} {sector:<20}")

    print('='*80 + '\n')


def analyze_ticker(db: StockMoveDB, ticker: str):
    """Analyze all moves for a specific ticker"""
    moves_df = db.get_all_moves()
    ticker_moves = moves_df[moves_df['ticker'] == ticker.upper()]

    if ticker_moves.empty:
        print(f"\nNo moves found for {ticker}")
        return

    print(f"\n{'='*70}")
    print(f"ANALYSIS FOR {ticker.upper()}")
    print('='*70)
    print(f"Total major moves: {len(ticker_moves)}")
    print(f"Average move size: {ticker_moves['percent_change'].abs().mean():.2f}%")
    print(f"Largest move:      {ticker_moves['percent_change'].abs().max():.2f}%")

    print(f"\nAll moves:")
    print(f"{'Date':<12} {'Change':>10} {'Volume':>15}")
    print('-'*40)
    for _, row in ticker_moves.iterrows():
        print(f"{row['move_date']:<12} {row['percent_change']:>9.2f}% {row['volume']:>15,}")

    # Show pre-move history for first move
    if not ticker_moves.empty:
        first_move_id = ticker_moves.iloc[0]['id']
        history = db.get_move_history(first_move_id)

        if not history.empty:
            print(f"\nPre-move history for {ticker_moves.iloc[0]['move_date']}:")
            print(f"{'Date':<12} {'Close':>10} {'Volume':>15} {'Days Before':>12}")
            print('-'*52)
            for _, row in history.head(10).iterrows():
                print(f"{row['date']:<12} {row['close_price']:>10.2f} {row['volume']:>15,} {int(row['days_before_move']):>12}")

    print('='*70 + '\n')


def export_to_csv(db: StockMoveDB, filepath: str):
    """Export moves to CSV file"""
    moves_df = db.get_all_moves()

    if moves_df.empty:
        print("No moves to export")
        return

    moves_df.to_csv(filepath, index=False)
    print(f"\nExported {len(moves_df)} moves to {filepath}")


def main():
    parser = argparse.ArgumentParser(description='Analyze stock move data')
    parser.add_argument('--summary', action='store_true', help='Show summary statistics')
    parser.add_argument('--top-movers', type=int, metavar='N', help='Show top N biggest moves')
    parser.add_argument('--ticker', type=str, help='Analyze specific ticker')
    parser.add_argument('--export', type=str, metavar='FILE', help='Export moves to CSV')
    parser.add_argument('--min-pct', type=float, help='Filter by minimum percent change')

    args = parser.parse_args()

    db = StockMoveDB()

    # If no args provided, show summary
    if not any(vars(args).values()):
        show_summary(db)
        return

    if args.summary:
        show_summary(db)

    if args.top_movers:
        show_top_movers(db, args.top_movers)

    if args.ticker:
        analyze_ticker(db, args.ticker)

    if args.export:
        export_to_csv(db, args.export)


if __name__ == '__main__':
    main()
