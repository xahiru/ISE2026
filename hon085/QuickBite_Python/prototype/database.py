"""Database setup for QuickBite.

We use SQLite. It keeps the whole database in one file (quickbite.db),
and Python already includes the sqlite3 module, so there is no database
server to install.
"""
import sqlite3

from werkzeug.security import generate_password_hash

from menu_data import ICONS, MENU, STAFF

DB_FILE = "quickbite.db"

# One table per thing the system stores. The CHECK rules stop bad data
# (for example a negative price) from ever being saved.
SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    sort  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS menu_items (
    id           INTEGER PRIMARY KEY,
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    name         TEXT NOT NULL,
    description  TEXT NOT NULL,
    price        INTEGER NOT NULL CHECK (price >= 0),
    icon         TEXT NOT NULL,
    is_available INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS option_groups (
    id         INTEGER PRIMARY KEY,
    item_id    INTEGER NOT NULL REFERENCES menu_items(id),
    name       TEXT NOT NULL,
    min_select INTEGER NOT NULL,
    max_select INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS options (
    id          INTEGER PRIMARY KEY,
    group_id    INTEGER NOT NULL REFERENCES option_groups(id),
    name        TEXT NOT NULL,
    extra_price INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS orders (
    id               INTEGER PRIMARY KEY,
    order_no         TEXT NOT NULL UNIQUE,
    customer_name    TEXT NOT NULL,
    phone            TEXT NOT NULL,
    fulfilment       TEXT NOT NULL CHECK (fulfilment IN ('PICKUP', 'DELIVERY')),
    address          TEXT,
    note             TEXT,
    subtotal         INTEGER NOT NULL,
    delivery_fee     INTEGER NOT NULL,
    discount         INTEGER NOT NULL,
    total            INTEGER NOT NULL,
    promo_code       TEXT,
    status           TEXT NOT NULL,
    payment_status   TEXT NOT NULL DEFAULT 'UNPAID',
    payment_method   TEXT,
    payment_ref      TEXT,
    payment_attempts INTEGER NOT NULL DEFAULT 0,
    created_at       TEXT NOT NULL,
    updated_at       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS order_items (
    id         INTEGER PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(id),
    item_id    INTEGER NOT NULL REFERENCES menu_items(id),
    name       TEXT NOT NULL,
    options    TEXT NOT NULL,
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL,
    line_total INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS status_history (
    id         INTEGER PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(id),
    status     TEXT NOT NULL,
    changed_by TEXT NOT NULL,
    changed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS staff_users (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('STAFF', 'MANAGER')),
    password_hash TEXT NOT NULL
);
"""


def connect(path=DB_FILE):
    """Open the database. Rows come back like dictionaries: row["name"]."""
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def seed(db):
    """Fill an empty database with the menu and the demo staff accounts."""
    if db.execute("SELECT COUNT(*) FROM categories").fetchone()[0] > 0:
        return  # already filled
    with db:  # one transaction: everything is saved, or nothing is
        for sort, category in enumerate(MENU):
            cat_id = db.execute("INSERT INTO categories (name, sort) VALUES (?, ?)",
                                (category["category"], sort)).lastrowid
            for item in category["items"]:
                item_id = db.execute(
                    "INSERT INTO menu_items (category_id, name, description, price, icon) VALUES (?, ?, ?, ?, ?)",
                    (cat_id, item["name"], item["description"], item["price"], ICONS[item["name"]])).lastrowid
                for group in item["groups"]:
                    group_id = db.execute(
                        "INSERT INTO option_groups (item_id, name, min_select, max_select) VALUES (?, ?, ?, ?)",
                        (item_id, group["name"], group["min"], group["max"])).lastrowid
                    for name, extra in group["options"]:
                        db.execute("INSERT INTO options (group_id, name, extra_price) VALUES (?, ?, ?)",
                                   (group_id, name, extra))
        for user in STAFF:
            db.execute("INSERT INTO staff_users (username, name, role, password_hash) VALUES (?, ?, ?, ?)",
                       (user["username"], user["name"], user["role"], generate_password_hash(user["password"])))


def setup(path=DB_FILE):
    """Open the database, create any missing tables and add the starting data."""
    db = connect(path)
    db.executescript(SCHEMA)
    seed(db)
    return db
