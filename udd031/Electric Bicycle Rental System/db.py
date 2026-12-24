"""All database work: one SQLite file, plain SQL, no ORM.

Every query in the project goes through the four helpers at the bottom, so a
reader can always see exactly what is sent to the database.
"""

import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ebike.db")

# The four tables of the system.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    phone         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'user',   -- user or admin
    balance       REAL    NOT NULL DEFAULT 0,
    created_at    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS stations (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT    NOT NULL,
    address  TEXT    NOT NULL,
    capacity INTEGER NOT NULL DEFAULT 20
);

CREATE TABLE IF NOT EXISTS bikes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    code       TEXT    NOT NULL UNIQUE,               -- the code on the QR label
    station_id INTEGER,                               -- empty while it is ridden
    battery    INTEGER NOT NULL DEFAULT 100,          -- percentage
    status     TEXT    NOT NULL DEFAULT 'available',  -- available, in_use, maintenance
    FOREIGN KEY (station_id) REFERENCES stations(id)
);

CREATE TABLE IF NOT EXISTS rentals (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL,
    bike_id          INTEGER NOT NULL,
    start_station_id INTEGER,
    end_station_id   INTEGER,
    start_time       TEXT    NOT NULL,
    end_time         TEXT,
    minutes          INTEGER,
    fee              REAL,
    status           TEXT    NOT NULL DEFAULT 'active',   -- active or completed
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (bike_id) REFERENCES bikes(id)
);
"""


def connect():
    """Open a connection; rows can be read by column name."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    conn = connect()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def query(sql, params=()):
    """Run a SELECT and return a list of rows."""
    conn = connect()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows


def query_one(sql, params=()):
    """Run a SELECT that returns zero or one row."""
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run an INSERT, UPDATE or DELETE and return the new row id."""
    conn = connect()
    cursor = conn.execute(sql, params)
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id
