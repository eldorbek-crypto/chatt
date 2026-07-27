import sqlite3
import logging
from bot.config import DB_PATH

logger = logging.getLogger(__name__)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema and default settings."""
    logger.info("Initializing SQLite database...")
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Users table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            telegram_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            balance REAL DEFAULT 0.0,
            referrer_id INTEGER,
            registered_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Orders table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            api_order_id INTEGER,
            service_id INTEGER NOT NULL,
            service_name TEXT NOT NULL,
            link TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            charge REAL NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(telegram_id) ON DELETE CASCADE
        )
        """)
        
        # Transactions table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL, -- 'charge', 'topup', 'promo', 'referral'
            description TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(telegram_id) ON DELETE CASCADE
        )
        """)
        
        # Promo codes table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS promo_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            reward_amount REAL NOT NULL,
            usages_limit INTEGER DEFAULT 1,
            usages_count INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # User promo codes (to verify single use per user)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_promo_codes (
            user_id INTEGER,
            promo_code_id INTEGER,
            used_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, promo_code_id),
            FOREIGN KEY (user_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY (promo_code_id) REFERENCES promo_codes(id) ON DELETE CASCADE
        )
        """)
        
        # Referrals table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER NOT NULL,
            referred_id INTEGER UNIQUE NOT NULL,
            bonus_received REAL DEFAULT 0.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (referrer_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
            FOREIGN KEY (referred_id) REFERENCES users(telegram_id) ON DELETE CASCADE
        )
        """)
        
        # Settings table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """)
        
        # Populate defaults
        cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('margin_percentage', '10')")
        cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('referral_bonus', '500')")
        
        conn.commit()
    logger.info("Database initialized successfully.")

# --- Users Helper Functions ---

def create_user(telegram_id: int, username: str, full_name: str, referrer_id: int = None) -> bool:
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (telegram_id, username, full_name, referrer_id) VALUES (?, ?, ?, ?)",
                (telegram_id, username, full_name, referrer_id)
            )
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        return False

def get_user(telegram_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        return cursor.fetchone()

def update_user_balance(telegram_id: int, amount: float) -> bool:
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET balance = balance + ? WHERE telegram_id = ?",
                (amount, telegram_id)
            )
            conn.commit()
            return True
    except Exception as e:
        logger.error(f"Error updating user balance: {e}")
        return False

def get_users_count() -> int:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        result = cursor.fetchone()
        return result[0] if result else 0

def get_all_users():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users")
        return cursor.fetchall()

# --- Settings ---

def get_setting(key: str, default: str) -> str:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row[0] if row else default

def set_setting(key: str, value: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
        conn.commit()

# --- Referrals Helper Functions ---

def add_referral(referrer_id: int, referred_id: int, bonus_received: float):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO referrals (referrer_id, referred_id, bonus_received) VALUES (?, ?, ?)",
            (referrer_id, referred_id, bonus_received)
        )
        conn.commit()

def get_referrals_count(telegram_id: int) -> int:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM referrals WHERE referrer_id = ?", (telegram_id,))
        result = cursor.fetchone()
        return result[0] if result else 0

def get_referral_earnings(telegram_id: int) -> float:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT SUM(bonus_received) FROM referrals WHERE referrer_id = ?", (telegram_id,))
        result = cursor.fetchone()
        return result[0] if result and result[0] is not None else 0.0

# --- Transactions ---

def create_transaction(user_id: int, amount: float, tx_type: str, description: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, ?, ?)",
            (user_id, amount, tx_type, description)
        )
        conn.commit()

# --- Promo Codes Helper Functions ---

def create_promo_code(code: str, reward_amount: float, usages_limit: int) -> bool:
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO promo_codes (code, reward_amount, usages_limit) VALUES (?, ?, ?)",
                (code.upper().strip(), reward_amount, usages_limit)
            )
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        return False

def get_promo_code(code: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM promo_codes WHERE code = ?", (code.upper().strip(),))
        return cursor.fetchone()

def delete_promo_code(code: str) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM promo_codes WHERE code = ?", (code.upper().strip(),))
        conn.commit()
        return cursor.rowcount > 0

def check_used_promo(user_id: int, promo_code_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM user_promo_codes WHERE user_id = ? AND promo_code_id = ?",
            (user_id, promo_code_id)
        )
        return cursor.fetchone() is not None

def use_promo_code(user_id: int, promo_id: int, code: str, reward: float) -> bool:
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            # Register usage for user
            cursor.execute(
                "INSERT INTO user_promo_codes (user_id, promo_code_id) VALUES (?, ?)",
                (user_id, promo_id)
            )
            # Increment usages count
            cursor.execute(
                "UPDATE promo_codes SET usages_count = usages_count + 1 WHERE id = ?",
                (promo_id,)
            )
            # Credit user balance & create transaction
            cursor.execute(
                "UPDATE users SET balance = balance + ? WHERE telegram_id = ?",
                (reward, user_id)
            )
            cursor.execute(
                "INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, 'promo', ?)",
                (user_id, reward, f"Promo code activated: {code}")
            )
            conn.commit()
            return True
    except Exception as e:
        logger.error(f"Error using promo code: {e}")
        return False

def get_all_promo_codes():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM promo_codes")
        return cursor.fetchall()

# --- Orders ---

def create_order(user_id: int, api_order_id: int, service_id: int, service_name: str, link: str, quantity: int, charge: float, status: str = 'Pending') -> int:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO orders (user_id, api_order_id, service_id, service_name, link, quantity, charge, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, api_order_id, service_id, service_name, link, quantity, charge, status)
        )
        conn.commit()
        return cursor.lastrowid

def get_user_orders(user_id: int, limit: int = 5, offset: int = 0):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user_id, limit, offset)
        )
        return cursor.fetchall()

def get_orders_count(user_id: int = None) -> int:
    with get_db() as conn:
        cursor = conn.cursor()
        if user_id:
            cursor.execute("SELECT COUNT(*) FROM orders WHERE user_id = ?", (user_id,))
        else:
            cursor.execute("SELECT COUNT(*) FROM orders")
        result = cursor.fetchone()
        return result[0] if result else 0

def update_order_status(api_order_id: int, status: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE orders SET status = ? WHERE api_order_id = ?",
            (status, api_order_id)
        )
        conn.commit()

def get_order_by_id(order_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        return cursor.fetchone()

def get_orders_stats():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT status, COUNT(*), SUM(charge) FROM orders GROUP BY status")
        rows = cursor.fetchall()
        
        # Calculate total revenue
        cursor.execute("SELECT SUM(charge) FROM orders")
        revenue_row = cursor.fetchone()
        revenue = revenue_row[0] if revenue_row and revenue_row[0] is not None else 0.0
        
        stats = {
            'revenue': revenue,
            'statuses': {row['status']: (row[1], row[2]) for row in rows}
        }
        return stats
