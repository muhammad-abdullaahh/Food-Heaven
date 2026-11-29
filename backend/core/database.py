import os
import re
import sqlite3
import threading

try:
    import psycopg
except ImportError:
    psycopg = None


def _get_database_url():
    url = os.environ.get('DATABASE_URL', '').strip()
    if not url:
        return ''
    if url.startswith('postgres://'):
        url = 'postgresql://' + url[len('postgres://'):]
    return url


def _translate_sql(sql, backend):
    if backend == 'postgres':
        # Translate ? placeholders to %s
        in_single = False
        out = []
        for ch in sql:
            if ch == "'":
                in_single = not in_single
                out.append(ch)
            elif ch == '?' and not in_single:
                out.append('%s')
            else:
                out.append(ch)
        sql = "".join(out)
        sql = re.sub(r'\bLIKE\b', 'ILIKE', sql, flags=re.IGNORECASE)
    return sql


class Database:
    """Thread-safe database manager supporting Supabase PostgreSQL and local SQLite."""

    def __init__(self, db_path=None):
        self.db_url = _get_database_url()
        default_sqlite = '/tmp/foodheaven.db' if os.environ.get('VERCEL') else 'foodheaven.db'
        self.db_path = db_path or os.environ.get('FOODHEAVEN_DB_PATH', default_sqlite)
        self.backend = 'postgres' if self.db_url else 'sqlite'
        self._local = threading.local()
        self._setup_lock = threading.RLock()
        self._is_setup = False

    def _create_connection(self):
        if self.backend == 'postgres':
            if psycopg is None:
                raise RuntimeError("psycopg is required for Supabase/PostgreSQL connections.")
            conn_url = self.db_url
            if 'sslmode=' not in conn_url and 'localhost' not in conn_url and '127.0.0.1' not in conn_url:
                sep = '&' if '?' in conn_url else '?'
                conn_url = f"{conn_url}{sep}sslmode=require"
            conn = psycopg.connect(conn_url, connect_timeout=10)
            conn.autocommit = True
            return conn
        else:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.row_factory = sqlite3.Row
            return conn

    @property
    def conn(self):
        conn = getattr(self._local, 'conn', None)
        if conn is not None and self.backend == 'postgres' and getattr(conn, 'closed', False):
            conn = None
            self._local.conn = None
            self._local.cursor = None
        if conn is None:
            conn = self._create_connection()
            self._local.conn = conn
        return conn

    @property
    def cursor(self):
        cursor = getattr(self._local, 'cursor', None)
        if cursor is not None and getattr(cursor, 'closed', False):
            cursor = None
            self._local.cursor = None
        if cursor is None:
            cursor = self.conn.cursor()
            self._local.cursor = cursor
        return cursor

    def ensure_setup(self):
        if not self._is_setup:
            self.setup()

    def execute(self, sql, params=None, _ensure=True):
        if _ensure and not self._is_setup:
            self.setup()
        sql = _translate_sql(sql, self.backend)
        params = params or ()
        cur = self.cursor
        try:
            cur.execute(sql, params)
        except Exception:
            if self.backend == 'postgres' and getattr(self.conn, 'closed', False):
                self._local.conn = None
                self._local.cursor = None
                cur = self.cursor
                cur.execute(sql, params)
            else:
                raise
        if self.backend == 'sqlite':
            self.conn.commit()
        return cur

    def fetchall(self, sql, params=None):
        cur = self.execute(sql, params)
        cols = [c[0] for c in cur.description] if cur.description else []
        rows = cur.fetchall()
        return [dict(zip(cols, row)) for row in rows]

    def fetchone(self, sql, params=None):
        cur = self.execute(sql, params)
        cols = [c[0] for c in cur.description] if cur.description else []
        row = cur.fetchone()
        return dict(zip(cols, row)) if row else None

    def setup(self):
        with self._setup_lock:
            if self._is_setup:
                return
            if self.backend == 'postgres':
                self._setup_postgres()
            else:
                self._setup_sqlite()
            self._is_setup = True

    def _setup_postgres(self):
        queries = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT DEFAULT '',
                is_staff BOOLEAN DEFAULT FALSE,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                last_login_at TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS menu_items (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                price DOUBLE PRECISION NOT NULL,
                category TEXT NOT NULL,
                image_url TEXT DEFAULT '',
                rating DOUBLE PRECISION DEFAULT 4.5,
                review_count INTEGER DEFAULT 0,
                is_available BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP NOT NULL DEFAULT NOW()
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                order_number TEXT UNIQUE NOT NULL,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                delivery_address TEXT NOT NULL,
                subtotal DOUBLE PRECISION NOT NULL,
                delivery_fee DOUBLE PRECISION NOT NULL DEFAULT 5.0,
                discount DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                tax DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                total DOUBLE PRECISION NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                promo_code TEXT DEFAULT '',
                special_instructions TEXT DEFAULT '',
                payment_method TEXT DEFAULT 'Cash on Delivery',
                user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                completed_date TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS order_items (
                id SERIAL PRIMARY KEY,
                order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                menu_item_id INTEGER REFERENCES menu_items(id) ON DELETE SET NULL,
                item_name TEXT NOT NULL,
                price DOUBLE PRECISION NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                customization TEXT DEFAULT ''
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS reservations (
                id SERIAL PRIMARY KEY,
                customer_name TEXT NOT NULL,
                phone_number TEXT NOT NULL,
                email TEXT NOT NULL,
                reservation_date DATE NOT NULL,
                reservation_time TIME NOT NULL,
                party_size INTEGER NOT NULL,
                table_number TEXT DEFAULT 'Table 1',
                reservation_type TEXT DEFAULT 'Standard',
                special_requests TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Confirmed',
                is_premium_table BOOLEAN DEFAULT FALSE,
                estimated_cost DOUBLE PRECISION DEFAULT 0.0,
                created_at TIMESTAMP NOT NULL DEFAULT NOW()
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS contact_messages (
                id SERIAL PRIMARY KEY,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone_number TEXT DEFAULT '',
                message TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT NOW()
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS loyalty_points (
                id SERIAL PRIMARY KEY,
                user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                points INTEGER DEFAULT 50,
                tier TEXT DEFAULT 'Silver',
                updated_at TIMESTAMP NOT NULL DEFAULT NOW()
            );
            """
        ]
        for q in queries:
            self.execute(q, _ensure=False)

    def _setup_sqlite(self):
        queries = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT DEFAULT '',
                is_staff BOOLEAN DEFAULT 0,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login_at TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                price REAL NOT NULL,
                category TEXT NOT NULL,
                image_url TEXT DEFAULT '',
                rating REAL DEFAULT 4.5,
                review_count INTEGER DEFAULT 0,
                is_available BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_number TEXT UNIQUE NOT NULL,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                delivery_address TEXT NOT NULL,
                subtotal REAL NOT NULL,
                delivery_fee REAL DEFAULT 5.0,
                discount REAL DEFAULT 0.0,
                tax REAL DEFAULT 0.0,
                total REAL NOT NULL,
                status TEXT DEFAULT 'Pending',
                promo_code TEXT DEFAULT '',
                special_instructions TEXT DEFAULT '',
                payment_method TEXT DEFAULT 'Cash on Delivery',
                user_id INTEGER REFERENCES users(id),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_date TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                menu_item_id INTEGER REFERENCES menu_items(id),
                item_name TEXT NOT NULL,
                price REAL NOT NULL,
                quantity INTEGER DEFAULT 1,
                customization TEXT DEFAULT ''
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone_number TEXT NOT NULL,
                email TEXT NOT NULL,
                reservation_date TEXT NOT NULL,
                reservation_time TEXT NOT NULL,
                party_size INTEGER NOT NULL,
                table_number TEXT DEFAULT 'Table 1',
                reservation_type TEXT DEFAULT 'Standard',
                special_requests TEXT DEFAULT '',
                status TEXT DEFAULT 'Confirmed',
                is_premium_table BOOLEAN DEFAULT 0,
                estimated_cost REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS contact_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone_number TEXT DEFAULT '',
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS loyalty_points (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                points INTEGER DEFAULT 50,
                tier TEXT DEFAULT 'Silver',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        ]
        for q in queries:
            self.execute(q, _ensure=False)


db = Database()
