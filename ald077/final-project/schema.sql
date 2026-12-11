-- QuickBite database schema (SQLite)
-- Running this file deletes all old data and creates empty tables.
PRAGMA user_version = 2;   -- schema version, checked when the app starts

DROP TABLE IF EXISTS order_status_history;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS menu_items;
DROP TABLE IF EXISTS restaurants;
DROP TABLE IF EXISTS users;

-- Every person who uses the system: customers, restaurant owners and riders.
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    phone         TEXT,
    password_hash TEXT NOT NULL,               -- never store plain passwords
    role          TEXT NOT NULL CHECK (role IN ('customer', 'restaurant', 'rider')),
    created_at    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- One restaurant per restaurant-owner account.
CREATE TABLE restaurants (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id     INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    category     TEXT NOT NULL,
    description  TEXT,
    emoji        TEXT NOT NULL DEFAULT '🍽️',          -- small logo
    image        TEXT NOT NULL DEFAULT 'img/food/bowl.webp',  -- cover photo
    delivery_fee REAL NOT NULL DEFAULT 4,
    min_order    REAL NOT NULL DEFAULT 20,
    eta_minutes  INTEGER NOT NULL DEFAULT 30,
    base_rating  REAL NOT NULL DEFAULT 4.5,
    is_open      INTEGER NOT NULL DEFAULT 1    -- 1 = open, 0 = closed
);

-- The dishes a restaurant sells.
CREATE TABLE menu_items (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    name          TEXT NOT NULL,
    description   TEXT,
    price         REAL NOT NULL CHECK (price > 0),
    category      TEXT NOT NULL DEFAULT 'Mains',
    image         TEXT NOT NULL DEFAULT 'img/food/bowl.webp',  -- path inside static/
    is_available  INTEGER NOT NULL DEFAULT 1   -- 0 = sold out
);

-- An order placed by a customer at one restaurant.
CREATE TABLE orders (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id    INTEGER NOT NULL REFERENCES users(id),
    restaurant_id  INTEGER NOT NULL REFERENCES restaurants(id),
    rider_id       INTEGER REFERENCES users(id),   -- empty until a rider takes the job
    status         TEXT NOT NULL DEFAULT 'PENDING',
    address        TEXT NOT NULL,
    note           TEXT,
    subtotal       REAL NOT NULL,
    delivery_fee   REAL NOT NULL,
    total          REAL NOT NULL,
    payment_method TEXT NOT NULL CHECK (payment_method IN ('card', 'cash')),
    payment_status TEXT NOT NULL,                  -- PAID, UNPAID or REFUNDED
    card_last4     TEXT,
    rating         INTEGER CHECK (rating BETWEEN 1 AND 5),
    review         TEXT,
    created_at     TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at     TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- The lines of an order. Name and price are copied so old orders
-- stay correct even if the restaurant later changes its menu.
CREATE TABLE order_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id     INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    menu_item_id INTEGER REFERENCES menu_items(id) ON DELETE SET NULL,
    name         TEXT NOT NULL,
    image        TEXT,
    price        REAL NOT NULL,
    quantity     INTEGER NOT NULL CHECK (quantity > 0)
);

-- Every status change, with its time. Used for the order tracking timeline.
CREATE TABLE order_status_history (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    status     TEXT NOT NULL,
    changed_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
