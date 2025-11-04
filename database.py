"""
SQLite database setup and operations for stock move data
"""
import sqlite3
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional
import config


class StockMoveDB:
    """Manages SQLite database for stock price movements"""

    def __init__(self, db_path: str = config.DB_PATH):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_database()

    def init_database(self):
        """Create database tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Main table: Major price moves
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS major_moves (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                move_date TEXT NOT NULL,
                open_price REAL,
                close_price REAL,
                high_price REAL,
                low_price REAL,
                volume INTEGER,
                percent_change REAL NOT NULL,
                move_type TEXT,  -- 'up' or 'down'
                market_cap REAL,
                sector TEXT,
                industry TEXT,
                collected_at TEXT,
                UNIQUE(ticker, move_date)
            )
        """)

        # Table: Daily price history before moves
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pre_move_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                move_id INTEGER NOT NULL,
                ticker TEXT NOT NULL,
                date TEXT NOT NULL,
                open_price REAL,
                high_price REAL,
                low_price REAL,
                close_price REAL,
                volume INTEGER,
                days_before_move INTEGER,
                FOREIGN KEY (move_id) REFERENCES major_moves(id),
                UNIQUE(move_id, date)
            )
        """)

        # Table: Stock metadata
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stock_metadata (
                ticker TEXT PRIMARY KEY,
                company_name TEXT,
                sector TEXT,
                industry TEXT,
                market_cap REAL,
                updated_at TEXT
            )
        """)

        # Create indexes for faster queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_moves_ticker
            ON major_moves(ticker)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_moves_date
            ON major_moves(move_date)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_moves_pct
            ON major_moves(percent_change)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_history_move
            ON pre_move_history(move_id)
        """)

        conn.commit()
        conn.close()

    def insert_major_move(self, move_data: Dict) -> Optional[int]:
        """Insert a major price move, return move_id"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT OR REPLACE INTO major_moves
                (ticker, move_date, open_price, close_price, high_price, low_price,
                 volume, percent_change, move_type, market_cap, sector, industry, collected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """, (
                move_data['ticker'],
                move_data['move_date'],
                move_data.get('open_price'),
                move_data.get('close_price'),
                move_data.get('high_price'),
                move_data.get('low_price'),
                move_data.get('volume'),
                move_data['percent_change'],
                move_data.get('move_type'),
                move_data.get('market_cap'),
                move_data.get('sector'),
                move_data.get('industry')
            ))
            conn.commit()
            move_id = cursor.lastrowid
            return move_id
        except sqlite3.IntegrityError:
            # Move already exists, get its ID
            cursor.execute("""
                SELECT id FROM major_moves
                WHERE ticker = ? AND move_date = ?
            """, (move_data['ticker'], move_data['move_date']))
            result = cursor.fetchone()
            return result[0] if result else None
        finally:
            conn.close()

    def insert_pre_move_history(self, move_id: int, history_df: pd.DataFrame):
        """Insert price history before a major move"""
        conn = sqlite3.connect(self.db_path)

        # Add move_id column
        history_df['move_id'] = move_id

        # Write to database
        history_df.to_sql('pre_move_history', conn, if_exists='append', index=False)
        conn.close()

    def get_all_moves(self, min_percent: Optional[float] = None) -> pd.DataFrame:
        """Retrieve all major moves, optionally filtered by minimum percentage"""
        conn = sqlite3.connect(self.db_path)

        query = "SELECT * FROM major_moves"
        if min_percent:
            query += f" WHERE ABS(percent_change) >= {min_percent}"
        query += " ORDER BY move_date DESC"

        df = pd.read_sql_query(query, conn)
        conn.close()
        return df

    def get_move_history(self, move_id: int) -> pd.DataFrame:
        """Get pre-move price history for a specific move"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query("""
            SELECT * FROM pre_move_history
            WHERE move_id = ?
            ORDER BY date ASC
        """, conn, params=(move_id,))
        conn.close()
        return df

    def get_stats(self) -> Dict:
        """Get database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stats = {}

        cursor.execute("SELECT COUNT(*) FROM major_moves")
        stats['total_moves'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT ticker) FROM major_moves")
        stats['unique_tickers'] = cursor.fetchone()[0]

        cursor.execute("SELECT AVG(percent_change), MAX(percent_change), MIN(percent_change) FROM major_moves")
        avg, max_move, min_move = cursor.fetchone()
        stats['avg_percent_change'] = avg
        stats['max_percent_change'] = max_move
        stats['min_percent_change'] = min_move

        cursor.execute("SELECT COUNT(*) FROM pre_move_history")
        stats['total_history_records'] = cursor.fetchone()[0]

        conn.close()
        return stats

    def ticker_exists(self, ticker: str, move_date: str) -> bool:
        """Check if a move already exists in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 1 FROM major_moves
            WHERE ticker = ? AND move_date = ?
        """, (ticker, move_date))
        exists = cursor.fetchone() is not None
        conn.close()
        return exists
