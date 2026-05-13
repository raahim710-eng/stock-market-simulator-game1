import sqlite3
from contextlib import contextmanager

DATABASE = 'stock_market_game.db'

@contextmanager
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                user_id TEXT UNIQUE,
                cash REAL DEFAULT 1000.0,
                level INTEGER DEFAULT 1,
                experience INTEGER DEFAULT 0,
                trades_count INTEGER DEFAULT 0,
                total_profit REAL DEFAULT 0.0,
                current_day INTEGER DEFAULT 1,
                game_status TEXT DEFAULT 'active'
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS portfolios (
                id INTEGER PRIMARY KEY,
                user_id TEXT,
                symbol TEXT,
                quantity INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS achievements (
                id INTEGER PRIMARY KEY,
                user_id TEXT,
                achievement_id TEXT,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        conn.commit()