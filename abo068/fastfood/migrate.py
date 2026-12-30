"""Idempotent migration for the Campus Crunch account/admin extension.

Run:
    python migrate.py
or point at another SQLite file:
    python migrate.py path/to/database.db

What it does:
- adds users.email when missing;
- rebuilds orders only when needed to add user_id and the Refunded payment
  status, copying every existing order and keeping order_items intact;
- creates the new indexes;
- seeds/repairs the three demo accounts.

It never deletes menu items or order history.
"""

import sqlite3
import sys
from pathlib import Path

from seed import DB_PATH, initialize_database, seed_users

ORDERS_TABLE_SQL = """
CREATE TABLE orders_new (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name    TEXT    NOT NULL,
    order_type       TEXT    NOT NULL CHECK (order_type IN ('pickup', 'delivery')),
    address          TEXT,
    user_id          INTEGER,
    subtotal         REAL    NOT NULL DEFAULT 0 CHECK (subtotal >= 0),
    delivery_fee     REAL    NOT NULL DEFAULT 0 CHECK (delivery_fee >= 0),
    tax              REAL    NOT NULL DEFAULT 0 CHECK (tax >= 0),
    discount         REAL    NOT NULL DEFAULT 0 CHECK (discount >= 0),
    promo_code       TEXT,
    total            REAL    NOT NULL CHECK (total >= 0),
    kitchen_note     TEXT    NOT NULL DEFAULT '',
    cutlery          INTEGER NOT NULL DEFAULT 1 CHECK (cutlery IN (0, 1)),
    payment_status   TEXT    NOT NULL DEFAULT 'Pending'
                     CHECK (payment_status IN ('Pending', 'Paid', 'Failed', 'Refunded')),
    status           TEXT    NOT NULL DEFAULT 'Received'
                     CHECK (status IN ('Received', 'Preparing', 'Ready',
                                       'Completed', 'Cancelled')),
    created_at       TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
)
"""


def table_columns(connection, table):
    return {
        row["name"]
        for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
    }


def migrate(database_path=DB_PATH):
    database_path = Path(database_path)
    if not database_path.exists():
        initialize_database(database_path)
        print(f"Fresh database created and seeded: {database_path}")
        return

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = OFF")

    try:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if not {"users", "orders", "order_items", "menu_items"}.issubset(tables):
            connection.close()
            initialize_database(database_path)
            print(f"Database completed and seeded: {database_path}")
            return

        # 1. users.email -----------------------------------------------------
        user_columns = table_columns(connection, "users")
        if "email" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN email TEXT")
            print("Added users.email")

        # 2. orders.user_id + Refunded payment status -----------------------
        order_columns = table_columns(connection, "orders")
        orders_sql = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'orders'"
        ).fetchone()["sql"] or ""
        needs_orders_rebuild = (
            "user_id" not in order_columns
            or "Refunded" not in orders_sql
        )

        if needs_orders_rebuild:
            connection.execute(ORDERS_TABLE_SQL)

            copy_columns = [
                "id", "customer_name", "order_type", "address", "subtotal",
                "delivery_fee", "tax", "discount", "promo_code", "total",
                "kitchen_note", "cutlery", "payment_status", "status",
                "created_at",
            ]
            copy_columns = [name for name in copy_columns if name in order_columns]
            joined = ", ".join(copy_columns)
            connection.execute(
                f"INSERT INTO orders_new ({joined}) SELECT {joined} FROM orders"
            )
            old_count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            connection.execute("DROP TABLE orders")
            connection.execute("ALTER TABLE orders_new RENAME TO orders")
            new_count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            if old_count != new_count:
                raise RuntimeError(
                    f"Order migration count mismatch: {old_count} != {new_count}"
                )
            print(f"Rebuilt orders table and preserved {new_count} orders")

        # 3. indexes and demo accounts --------------------------------------
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_unique
            ON users (email) WHERE email IS NOT NULL
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_orders_status_created "
            "ON orders (status, created_at)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders (user_id)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_order_items_order "
            "ON order_items (order_id)"
        )

        seed_users(connection)
        connection.commit()

        connection.execute("PRAGMA foreign_keys = ON")
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise RuntimeError(f"Foreign key problems after migration: {violations}")
        print(f"Migration complete: {database_path}")
        print("Demo accounts: admin/admin123, staff/staff123, customer1/customer123")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    migrate(Path(sys.argv[1]) if len(sys.argv) > 1 else DB_PATH)
