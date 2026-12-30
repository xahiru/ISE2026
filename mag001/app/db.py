import sqlite3
from datetime import datetime

import click
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))


def query_one(query, args=()):
    return get_db().execute(query, args).fetchone()


def query_all(query, args=()):
    return get_db().execute(query, args).fetchall()


def execute(query, args=()):
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    return cur


def init_app(app):
    app.teardown_appcontext(close_db)


sqlite3.register_converter("timestamp", lambda v: datetime.fromisoformat(v.decode()))
