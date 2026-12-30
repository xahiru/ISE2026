"""Data access layer: SQLite connection, schema and sample data."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user','admin')),
    unpaid_balance REAL NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stations (
    station_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    area TEXT NOT NULL,
    total_slots INTEGER NOT NULL CHECK (total_slots > 0),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','inactive'))
);
CREATE TABLE IF NOT EXISTS power_banks (
    bank_id INTEGER PRIMARY KEY AUTOINCREMENT,
    qr_code TEXT NOT NULL UNIQUE,
    station_id INTEGER REFERENCES stations(station_id),
    status TEXT NOT NULL DEFAULT 'available'
        CHECK (status IN ('available','rented','faulty','maintenance','lost'))
);
CREATE TABLE IF NOT EXISTS rentals (
    rental_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    bank_id INTEGER NOT NULL REFERENCES power_banks(bank_id),
    start_station_id INTEGER NOT NULL REFERENCES stations(station_id),
    end_station_id INTEGER REFERENCES stations(station_id),
    start_time TEXT NOT NULL,
    end_time TEXT,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active','overdue','payment_pending','completed','lost')),
    base_fee REAL NOT NULL DEFAULT 0,
    overdue_penalty REAL NOT NULL DEFAULT 0,
    compensation_fee REAL NOT NULL DEFAULT 0,
    penalty_applied INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS payments (
    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    rental_id INTEGER NOT NULL REFERENCES rentals(rental_id),
    amount REAL NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('approved','declined')),
    paid_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rental_audit_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    rental_id INTEGER NOT NULL REFERENCES rentals(rental_id),
    old_status TEXT,
    new_status TEXT NOT NULL,
    changed_by INTEGER REFERENCES users(user_id),
    changed_at TEXT NOT NULL,
    note TEXT
);
"""

def get_conn(path):
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)  # autocommit; we BEGIN manually
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

@contextmanager
def transaction(conn):
    """One atomic transaction. BEGIN IMMEDIATE takes the write lock first, so two users
    can never rent the same power bank at once (NFR8)."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise

def init_db(conn, seed=True):
    conn.executescript(SCHEMA)
    if seed and conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("INSERT INTO users (full_name,email,phone,password_hash,role,created_at) VALUES (?,?,?,?,?,?)",
                     ("Administrator", "admin@powerbank.local", "", generate_password_hash("Admin@123"), "admin", now))
        conn.execute("INSERT INTO users (full_name,email,phone,password_hash,role,created_at) VALUES (?,?,?,?,?,?)",
                     ("Demo User", "user@demo.com", "13800000000", generate_password_hash("User@123"), "user", now))
        for name, area, slots in [("Library Station", "Campus North", 8),
                                  ("Canteen Station", "Campus South", 6),
                                  ("Metro Exit A", "Metro", 10)]:
            conn.execute("INSERT INTO stations (name,area,total_slots) VALUES (?,?,?)", (name, area, slots))
        banks = [("PB-0001", 1, "available"), ("PB-0002", 1, "available"), ("PB-0003", 2, "available"),
                 ("PB-0004", 3, "available"), ("PB-0005", 3, "faulty"), ("PB-0006", 2, "available")]
        for qr, st, status in banks:
            conn.execute("INSERT INTO power_banks (qr_code,station_id,status) VALUES (?,?,?)", (qr, st, status))
