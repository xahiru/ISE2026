"""
Database layer for QuickBite.

All SQL access goes through the small helpers in this file:
  query()   -> read rows
  execute() -> insert / update / delete and save (commit)
"""
import sqlite3

from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db():
    """Open one database connection per request and reuse it."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row          # rows behave like dictionaries
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query(sql, args=(), one=False):
    rows = get_db().execute(sql, args).fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, args=()):
    conn = get_db()
    cursor = conn.execute(sql, args)
    conn.commit()
    return cursor.lastrowid


def init_app(app):
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command():
        """Delete all data and create fresh demo data:  flask --app app init-db"""
        init_db()
        print("Database reset with demo data.")


SCHEMA_VERSION = 2


def schema_is_current():
    """True if the database file exists and was made by this version of schema.sql."""
    return get_db().execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION


def init_db(seed=True):
    conn = get_db()
    with current_app.open_resource("schema.sql") as f:
        conn.executescript(f.read().decode("utf-8"))
    if seed:
        seed_demo_data(conn)
    conn.commit()


# --------------------------------------------------------------------------
# Demo data, so the system can be shown straight away.
# Every demo account uses the password:  demo123
# --------------------------------------------------------------------------
DEMO_PASSWORD = "demo123"

F = "img/food/"   # folder of the demo photos (inside static/)

DEMO_RESTAURANTS = [
    {
        "owner": ("Chen Burger", "burger@demo.com"),
        "name": "Burger House", "category": "Burgers", "emoji": "🍔", "image": F + "burger.webp",
        "description": "Flame-grilled smash burgers, crispy chicken and golden fries.",
        "delivery_fee": 5, "min_order": 25, "eta": 25, "rating": 4.7, "open": 1,
        "menu": [
            ("Double Smash Burger", "Two beef patties, cheddar, pickles, onion and house sauce", 38, "Burgers", "burger"),
            ("Club Sandwich", "Turkey ham, cheese, lettuce and tomato on toasted wholegrain", 26, "Burgers", "sandwich"),
            ("Crispy Fried Chicken (5 pcs)", "Southern-style crunchy chicken with fresh chili", 32, "Sides", "chicken"),
            ("French Fries", "Skin-on fries with sea salt and spicy dip", 12, "Sides", "fries"),
        ],
    },
    {
        "owner": ("Ma Noodle", "noodle@demo.com"),
        "name": "Lanzhou Noodle Bar", "category": "Chinese", "emoji": "🍜", "image": F + "noodles.webp",
        "description": "Wok-fried noodles and handmade dumplings, cooked fresh every day.",
        "delivery_fee": 3, "min_order": 15, "eta": 20, "rating": 4.8, "open": 1,
        "menu": [
            ("Beef Stir-fried Noodles", "Wok-fried noodles with beef, broccoli and carrot", 22, "Noodles", "noodles"),
            ("Pork Dumplings (8 pcs)", "Handmade dumplings with black sesame", 18, "Dumplings", "dumplings"),
            ("Egg Fried Rice", "Fried rice with egg, spring onion and vegetables", 16, "Rice", "rice"),
            ("Tomato Egg Soup", "Light home-style soup, perfect with noodles", 12, "Soup", "soup"),
        ],
    },
    {
        "owner": ("Luca Rossi", "pizza@demo.com"),
        "name": "Pizza Corner", "category": "Pizza", "emoji": "🍕", "image": F + "pizza.webp",
        "description": "Wood-fired Neapolitan pizza with a soft, airy crust.",
        "delivery_fee": 6, "min_order": 40, "eta": 35, "rating": 4.6, "open": 1,
        "menu": [
            ("Margherita Pizza", "San Marzano tomato, mozzarella, fresh basil", 48, "Pizza", "pizza"),
            ("Garden Salad", "Mixed leaves, egg, tomato, red cabbage and vinaigrette", 26, "Starters", "salad"),
            ("Tomato Basil Soup", "Creamy roasted tomato soup with toasted bread", 15, "Starters", "soup"),
        ],
    },
    {
        "owner": ("Sato Ken", "sushi@demo.com"),
        "name": "Tokyo Sushi", "category": "Japanese", "emoji": "🍣", "image": F + "sushi.webp",
        "description": "Fresh salmon rolls, poke and Japanese rice bowls.",
        "delivery_fee": 6, "min_order": 40, "eta": 30, "rating": 4.9, "open": 1,
        "menu": [
            ("Salmon Maki Rolls (8 pcs)", "Fresh salmon, cream cheese and tobiko", 48, "Sushi", "sushi"),
            ("Salmon Poke Bowl", "Salmon, cucumber, edamame, corn and pickled ginger", 45, "Bowls", "poke"),
            ("Teriyaki Chicken Rice Bowl", "Grilled chicken, kale and saffron rice", 36, "Bowls", "bowl"),
        ],
    },
    {
        "owner": ("Diego Ruiz", "taco@demo.com"),
        "name": "Taco Fiesta", "category": "Mexican", "emoji": "🌮", "image": F + "taco.webp",
        "description": "Street tacos and loaded burritos with homemade salsa.",
        "delivery_fee": 4, "min_order": 25, "eta": 25, "rating": 4.5, "open": 1,
        "menu": [
            ("Beef Street Tacos (3 pcs)", "Slow-cooked beef, onion, coriander and lime", 30, "Tacos", "taco"),
            ("Chicken Burrito", "Rice, beans, chicken and guacamole with tortilla chips", 34, "Burritos", "burrito"),
            ("Salsa Fries", "Fries with spicy salsa dip", 14, "Sides", "fries"),
        ],
    },
    {
        "owner": ("Raj Kumar", "curry@demo.com"),
        "name": "Spice Route", "category": "Indian", "emoji": "🍛", "image": F + "curry.webp",
        "description": "Rich curries and fragrant rice from northern India.",
        "delivery_fee": 4, "min_order": 30, "eta": 30, "rating": 4.7, "open": 1,
        "menu": [
            ("Butter Chicken Curry", "Tender chicken in a creamy tomato and cashew sauce", 42, "Curries", "curry"),
            ("Vegetable Pulao", "Basmati rice with vegetables and spring onion", 20, "Rice", "rice"),
            ("Chicken 65", "Spicy deep-fried chicken bites", 28, "Starters", "chicken"),
        ],
    },
    {
        "owner": ("Lily Green", "green@demo.com"),
        "name": "Green Bowl", "category": "Healthy", "emoji": "🥗", "image": F + "salad.webp",
        "description": "Fresh salads and protein bowls for a lighter meal.",
        "delivery_fee": 3, "min_order": 20, "eta": 20, "rating": 4.4, "open": 0,
        "menu": [
            ("Rainbow Salad", "Seasonal vegetables, egg and lemon dressing", 28, "Salads", "salad"),
            ("Grilled Chicken Power Bowl", "Chicken breast, kale and turmeric rice", 38, "Bowls", "bowl"),
            ("Salmon & Avocado Poke", "Salmon, cucumber, corn and sesame", 42, "Bowls", "poke"),
        ],
    },
]


def _add_user(conn, name, email, role, phone):
    cur = conn.execute(
        "INSERT INTO users (name, email, phone, password_hash, role) VALUES (?, ?, ?, ?, ?)",
        (name, email, phone, generate_password_hash(DEMO_PASSWORD), role),
    )
    return cur.lastrowid


def seed_demo_data(conn):
    customer_id = _add_user(conn, "Ali Hassan", "customer@demo.com", "customer", "138 0000 1111")
    _add_user(conn, "Wang Lei", "rider@demo.com", "rider", "139 0000 2222")
    _add_user(conn, "Zhang Wei", "rider2@demo.com", "rider", "139 0000 3333")

    restaurant_ids = {}
    for i, r in enumerate(DEMO_RESTAURANTS):
        owner_id = _add_user(conn, r["owner"][0], r["owner"][1], "restaurant", f"0871 6500 00{i}{i}")
        cur = conn.execute(
            """INSERT INTO restaurants (owner_id, name, category, description, emoji, image,
                                        delivery_fee, min_order, eta_minutes, base_rating, is_open)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (owner_id, r["name"], r["category"], r["description"], r["emoji"], r["image"],
             r["delivery_fee"], r["min_order"], r["eta"], r["rating"], r["open"]),
        )
        restaurant_ids[r["name"]] = cur.lastrowid
        for name, desc, price, category, photo in r["menu"]:
            conn.execute(
                """INSERT INTO menu_items (restaurant_id, name, description, price, category, image)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (cur.lastrowid, name, desc, price, category, F + photo + ".webp"),
            )

    # One finished order from yesterday, so "My Orders" is not empty in the demo.
    rid = restaurant_ids["Lanzhou Noodle Bar"]
    rider = conn.execute("SELECT id FROM users WHERE email = 'rider@demo.com'").fetchone()[0]
    cur = conn.execute(
        """INSERT INTO orders (customer_id, restaurant_id, rider_id, status, address, subtotal,
                               delivery_fee, total, payment_method, payment_status, card_last4,
                               rating, review, created_at, updated_at)
           VALUES (?, ?, ?, 'DELIVERED', 'Yunnan University, Chenggong Campus, Dorm 5', 40, 3, 43,
                   'card', 'PAID', '4242', 5, 'Hot and fast, great noodles and dumplings!',
                   datetime('now', 'localtime', '-1 day'), datetime('now', 'localtime', '-1 day', '+28 minutes'))""",
        (customer_id, rid, rider),
    )
    order_id = cur.lastrowid
    for name, price, qty in [("Beef Stir-fried Noodles", 22, 1), ("Pork Dumplings (8 pcs)", 18, 1)]:
        item = conn.execute("SELECT id, image FROM menu_items WHERE name = ?", (name,)).fetchone()
        conn.execute(
            """INSERT INTO order_items (order_id, menu_item_id, name, image, price, quantity)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (order_id, item[0], name, item[1], price, qty),
        )
    for status, minutes in [("PENDING", 0), ("ACCEPTED", 2), ("PREPARING", 3), ("READY", 12),
                            ("PICKED_UP", 15), ("DELIVERED", 28)]:
        conn.execute(
            """INSERT INTO order_status_history (order_id, status, changed_at)
               VALUES (?, ?, datetime('now', 'localtime', '-1 day', ?))""",
            (order_id, status, f"+{minutes} minutes"),
        )
