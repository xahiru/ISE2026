-- ---------------------------------------------------------------------------
-- Campus Crunch - Food Ordering System schema
-- SQLite, accessed through Python's built-in sqlite3 module.
-- ---------------------------------------------------------------------------

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS menu_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    category    TEXT    NOT NULL CHECK (
                    category IN ('Burgers', 'Pizza', 'Deals', 'Sides',
                                 'Grill', 'Drinks', 'Desserts')
                ),
    description TEXT    NOT NULL DEFAULT '',
    price       REAL    NOT NULL CHECK (price >= 0),
    old_price   REAL    CHECK (old_price IS NULL OR old_price >= price),
    image       TEXT    NOT NULL DEFAULT '',
    emoji       TEXT    NOT NULL DEFAULT '🍽️',
    badge       TEXT,
    is_popular  INTEGER NOT NULL DEFAULT 0 CHECK (is_popular IN (0, 1)),
    available   INTEGER NOT NULL DEFAULT 1 CHECK (available IN (0, 1))
);

-- Customers, staff and admins all share this table.
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    email         TEXT    UNIQUE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'customer'
                  CHECK (role IN ('customer', 'staff', 'admin'))
);

-- user_id is nullable so guest checkout remains allowed.
-- payment_status includes Refunded for customer cancellations.
CREATE TABLE IF NOT EXISTS orders (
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
);

CREATE TABLE IF NOT EXISTS order_items (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id      INTEGER NOT NULL,
    menu_item_id  INTEGER NOT NULL,
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    customisation TEXT    NOT NULL DEFAULT '',
    price         REAL    NOT NULL CHECK (price >= 0),
    FOREIGN KEY (order_id)     REFERENCES orders (id)     ON DELETE CASCADE,
    FOREIGN KEY (menu_item_id) REFERENCES menu_items (id)
);

CREATE INDEX IF NOT EXISTS idx_orders_status_created
    ON orders (status, created_at);
CREATE INDEX IF NOT EXISTS idx_orders_user_id
    ON orders (user_id);
CREATE INDEX IF NOT EXISTS idx_order_items_order
    ON order_items (order_id);
