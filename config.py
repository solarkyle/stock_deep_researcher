"""
Configuration for stock move data collection
"""
from datetime import datetime, timedelta

# Data Collection Parameters
MOVE_THRESHOLD = 20.0  # Minimum percentage move to capture
LOOKBACK_DAYS = 365  # How far back to scan for moves
PRE_MOVE_DAYS = 30  # Days of price history to collect before each move

# Date range for scanning
END_DATE = datetime.now()
START_DATE = END_DATE - timedelta(days=LOOKBACK_DAYS)

# Database
DB_PATH = "data/stock_moves.db"

# Stock Universe
# Start with major indices for speed, can expand later
STOCK_LISTS = {
    "sp500": True,      # S&P 500 stocks
    "nasdaq100": True,  # Nasdaq 100
    "russell2000": False,  # Russell 2000 (many stocks, slower)
}

# Data collection settings
MAX_WORKERS = 5  # Parallel processing workers
RETRY_ATTEMPTS = 3  # Retry failed downloads
CACHE_DAYS = 1  # Cache stock data for N days

# Logging
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
LOG_FILE = "data/collection.log"
