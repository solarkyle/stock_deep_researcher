# Stock Deep Researcher - Phase 1: Data Collection

An agentic research system for discovering predictive patterns in stock price movements. This system identifies stocks with major price moves (20%+ in a single day) and collects detailed data for pattern analysis.

## Project Goal

Find signals that occur BEFORE major price moves so we can identify opportunities to buy cheap options on stocks without announced catalysts.

## Phase 1: Data Collection System

This phase builds a robust data collection pipeline that:
- Scans major stock indices (S&P 500, NASDAQ 100) for 20%+ single-day moves
- Collects detailed price and volume data
- Stores 30 days of pre-move history for pattern detection
- Organizes data in SQLite for easy analysis

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### Option 1: Demo Data (Recommended for Testing)

Test the system with synthetic demo data first:

```bash
# Generate demo data
python demo_data.py

# Analyze it
python analyze_moves.py --summary
python analyze_moves.py --top-movers 10
python example_analysis.py
```

This creates 8 realistic stock moves with 30 days of pre-move history so you can explore the system without API rate limits.

### Option 2: Real Data from S&P 500

**Note:** Yahoo Finance has rate limits that may block automated access. If you encounter 403 errors, wait a few hours or use demo data for testing.

```bash
# Collect real data
python collect_moves.py --sp500
```

This will:
- Scan all S&P 500 stocks for the past year
- Find all days with 20%+ moves
- Collect 30 days of price history before each move
- Store everything in `data/stock_moves.db`

### View Results

```bash
# Summary statistics
python analyze_moves.py --summary

# Top movers
python analyze_moves.py --top-movers 20

# Specific stock
python analyze_moves.py --ticker NVDA

# Run all analysis examples
python example_analysis.py
```

## Configuration

Edit `config.py` to customize:

```python
MOVE_THRESHOLD = 20.0      # Minimum percentage move
LOOKBACK_DAYS = 365        # How far back to scan
PRE_MOVE_DAYS = 30         # Days of history before each move
```

## Advanced Usage

### Scan Multiple Indices

```bash
python collect_moves.py --sp500 --nasdaq100
```

### Custom Threshold

```bash
python collect_moves.py --sp500 --threshold 15
```

### Custom Time Period

```bash
python collect_moves.py --sp500 --days 180
```

### Use Custom Ticker List

Create a text file with tickers (one per line):
```
AAPL
MSFT
GOOGL
```

Then run:
```bash
python collect_moves.py --custom-list my_tickers.txt
```

### Skip History Collection (Faster)

```bash
python collect_moves.py --sp500 --skip-history
```

Later, collect history separately:
```bash
python collect_moves.py --skip-scan
```

### Export Data to CSV

```bash
python analyze_moves.py --export moves.csv
```

## Database Schema

### major_moves table
- Stores each 20%+ move with full details
- Includes: date, ticker, OHLCV data, sector, industry

### pre_move_history table
- 30 days of price data before each move
- Linked to major_moves via move_id

### stock_metadata table
- Company information and fundamentals

## Data Access Examples

### Python/Pandas

```python
from database import StockMoveDB
import pandas as pd

db = StockMoveDB()

# Get all moves
moves = db.get_all_moves()

# Get moves over 30%
big_moves = db.get_all_moves(min_percent=30)

# Get pre-move history
history = db.get_move_history(move_id=1)
```

### Direct SQL

```python
import sqlite3
conn = sqlite3.connect('data/stock_moves.db')

# Find moves with no obvious catalyst (placeholder for Phase 2)
query = """
    SELECT ticker, move_date, percent_change
    FROM major_moves
    WHERE ABS(percent_change) > 25
    ORDER BY ABS(percent_change) DESC
"""
df = pd.read_sql(query, conn)
```

## File Structure

```
stock_deep_researcher/
├── config.py              # Configuration settings
├── database.py            # SQLite database operations
├── stock_universe.py      # Stock list fetchers
├── move_scanner.py        # Core scanning logic
├── collect_moves.py       # Main collection script
├── analyze_moves.py       # Analysis utilities
├── demo_data.py           # Generate synthetic demo data
├── example_analysis.py    # Analysis examples
├── requirements.txt       # Dependencies
├── data/
│   ├── stock_moves.db    # SQLite database
│   └── collection.log    # Log file
```

## Next Steps (Future Phases)

**Phase 2 - Context Discovery:**
- Web scraping to find what caused each move
- Categorize by catalyst type
- Identify moves with NO public catalyst

**Phase 3 - Signal Detection:**
- Analyze pre-move patterns
- Detect unusual volume, price action
- SEC Form 4 filing analysis

**Phase 4 - Predictive Models:**
- Build signal combinations
- Backtest strategies
- Calculate theoretical options returns

## Troubleshooting

### Yahoo Finance 403 Errors
Yahoo Finance frequently blocks automated access. If you see 403 errors:
- **Use demo data for testing**: `python demo_data.py`
- Wait a few hours before retrying
- Use a VPN or different network
- Run in smaller batches with longer delays

### No data collected
- Check internet connection
- Verify tickers are valid
- Try with `--threshold 15` for more results
- Use demo data to test the system: `python demo_data.py`

### API rate limits
- System includes delays and retry logic
- For large scans, run overnight
- Consider running in batches
- Use demo data for development and testing

### Database locked
- Close any programs accessing the database
- Delete `data/stock_moves.db` to start fresh

## Performance Notes

- S&P 500 scan: ~10-15 minutes
- NASDAQ 100: ~5-7 minutes
- History collection: ~2-3 minutes per 100 moves

## License

MIT - Use freely for research and trading
