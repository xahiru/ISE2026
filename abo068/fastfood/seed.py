"""Create the SQLite database, demo menu and role-based demo accounts.

The app calls initialize_database() automatically on first start. You can also
run this file directly:  python seed.py
"""

import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "instance" / "campus_crunch.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"

# (username, email, plain_password, role). Passwords are hashed below.
SEED_USERS = [
    ("admin", "admin@campuscruch.local", "admin123", "admin"),
    ("staff", "staff@campuscruch.local", "staff123", "staff"),
    ("customer1", "customer1@campuscruch.local", "customer123", "customer"),
]

# (id, name, category, description, price, old_price, image, emoji, badge,
#  is_popular). All prices are in Chinese yuan (CNY).
MENU_ITEMS = [
    (1, "Smoky Smash Burger", "Burgers",
     "Double smashed beef, melted cheddar, pickles and our smoky house sauce.",
     36, 42, "img/burger-smash.jpg", "🍔", "Bestseller", 1),
    (2, "Double Cheese Smash", "Burgers",
     "Two beef patties, double cheese, caramelised onions and burger sauce.",
     42, None, "img/burger-double.jpg", "🍔", None, 1),
    (3, "Crispy Chicken Burger", "Burgers",
     "Buttermilk-fried chicken, crunchy slaw, pickles and spicy mayo.",
     30, None, "img/burger-chicken.jpg", "🍔", None, 0),
    (4, "Mushroom Swiss Burger", "Burgers",
     "Smashed beef, sautéed mushrooms, Swiss cheese and garlic aioli.",
     38, None, "img/burger-mushroom.jpg", "🍔", None, 0),

    (5, "Stone-Baked Margherita", "Pizza",
     "San Marzano tomato, fior di latte mozzarella and fresh basil.",
     48, None, "img/pizza-margherita.jpg", "🍕", "Bestseller", 1),
    (6, "Pepperoni Feast", "Pizza",
     "Double pepperoni, mozzarella and chilli honey on a stone-baked base.",
     58, 68, "img/pizza-pepperoni.jpg", "🍕", "Deal", 1),
    (7, "BBQ Chicken Pizza", "Pizza",
     "Smoky BBQ chicken, red onion, mozzarella and fresh coriander.",
     55, None, "img/pizza-bbq.jpg", "🍕", None, 0),
    (8, "Veggie Supreme", "Pizza",
     "Roasted peppers, olives, mushrooms, sweetcorn and mozzarella.",
     52, None, "img/pizza-veggie.jpg", "🍕", None, 0),

    (9, "Family Feast Box", "Deals",
     "Two burgers, loaded fries, four wings and two drinks. Built to share.",
     118, 138, "img/family-feast.jpg", "🎉", "Deal", 1),
    (10, "Burger + Fries Combo", "Deals",
     "Any smash burger with loaded fries and a soft drink.",
     42, 50, "img/burger-smash.jpg", "🍟", "Deal", 1),
    (11, "Pizza Night Deal", "Deals",
     "Two stone-baked pizzas and two lemonades for movie night.",
     88, 108, "img/pizza-margherita.jpg", "🍕", "Deal", 0),

    (12, "Loaded Fries", "Sides",
     "Crispy fries loaded with cheese sauce, jalapeños and spring onion.",
     22, None, "img/fries-loaded.jpg", "🍟", "Bestseller", 1),
    (13, "Garlic Bread", "Sides",
     "Toasted garlic butter baguette with herbs and a side of marinara.",
     18, None, "img/garlic-bread.jpg", "🥖", None, 0),
    (14, "Onion Rings", "Sides",
     "Golden beer-battered onion rings with a smoky chipotle dip.",
     20, None, "img/onion-rings.jpg", "🧅", None, 0),

    (15, "Charcoal Grilled Chicken", "Grill",
     "Half chicken marinated overnight, charred over an open flame.",
     58, None, "img/grill-chicken.jpg", "🍗", "Bestseller", 1),
    (16, "Chicken Seekh Kebab", "Grill",
     "Spiced chicken kebabs grilled on skewers, served with mint chutney.",
     48, None, "img/kebab.jpg", "🍢", None, 0),

    (17, "Fresh Lemonade", "Drinks",
     "Cold-pressed lemons, mint and a splash of sparkling water.",
     14, None, "img/lemonade.jpg", "🍋", None, 0),
    (18, "Chilled Cola", "Drinks",
     "Ice-cold cola, served in a 500 ml bottle.",
     8, None, "img/cola.jpg", "🥤", None, 0),
    (19, "Mango Shake", "Drinks",
     "Creamy mango milkshake topped with whipped cream.",
     18, None, "img/mango-shake.jpg", "🥭", None, 1),

    (20, "Chocolate Lava Cake", "Desserts",
     "Warm chocolate cake with a molten centre and vanilla cream.",
     22, None, "img/lava-cake.jpg", "🍫", "Bestseller", 1),
    (21, "Fudge Brownie", "Desserts",
     "Dense chocolate brownie with a fudge glaze and toasted walnuts.",
     18, None, "img/brownie.jpg", "🍰", None, 0),
]


def seed_users(connection):
    """Insert or complete the three demo accounts without deleting data.

    This helper is shared by fresh installs and migrate.py. Existing accounts
    keep their password hash; missing emails/roles are filled in safely.
    """
    for username, email, password, role in SEED_USERS:
        existing = connection.execute(
            "SELECT id, email, role FROM users WHERE username = ?", (username,)
        ).fetchone()
        if existing is None:
            connection.execute(
                """
                INSERT INTO users (username, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (username, email, generate_password_hash(password), role),
            )
        else:
            # Older databases only had a staff account and no email column.
            if not existing["email"]:
                connection.execute(
                    "UPDATE users SET email = ? WHERE id = ?",
                    (email, existing["id"]),
                )
            if existing["role"] != role and username in ("admin", "staff", "customer1"):
                connection.execute(
                    "UPDATE users SET role = ? WHERE id = ?",
                    (role, existing["id"]),
                )


def initialize_database(database_path=DB_PATH):
    """Create tables and insert the demo menu and accounts if missing."""
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
            connection.executescript(schema_file.read())

        connection.executemany(
            """
            INSERT OR IGNORE INTO menu_items
                (id, name, category, description, price, old_price, image,
                 emoji, badge, is_popular, available)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            MENU_ITEMS,
        )

        seed_users(connection)

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
    print(f"Database ready: {DB_PATH}")
    print("Demo accounts:")
    print("  admin     / admin123     (admin)")
    print("  staff     / staff123     (staff)")
    print("  customer1 / customer123  (customer)")
