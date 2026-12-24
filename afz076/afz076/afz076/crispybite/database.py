"""SQLite helpers, schema and seed data for Zippy."""
import os, sqlite3
from flask import g
from werkzeug.security import generate_password_hash

DB = os.path.join(os.path.dirname(__file__), "crispybite.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT, role TEXT DEFAULT 'customer');
CREATE TABLE IF NOT EXISTS menu_items(id INTEGER PRIMARY KEY, category TEXT, name TEXT, description TEXT, price REAL, image TEXT, available INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS item_options(id INTEGER PRIMARY KEY, item_id INTEGER, kind TEXT, name TEXT, price REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS promo_codes(code TEXT PRIMARY KEY, percent INTEGER);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, order_type TEXT, address TEXT, status TEXT DEFAULT 'Received', payment_method TEXT, subtotal REAL, discount REAL, delivery_fee REAL, total REAL, promo TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY, order_id INTEGER, name TEXT, details TEXT, qty INTEGER, line_total REAL);
"""

ITEMS = [  # category, name, description, price, image
    ("Burgers", "Crispy Burger", "Crunchy chicken fillet, lettuce and mayo in a soft bun.", 18, "crispy-burger.jpg"),
    ("Burgers", "Spicy Burger", "Hot-spiced fillet with peppery sauce.", 19, "spicy-burger.jpg"),
    ("Burgers", "Beef Burger", "Grilled beef patty, pickles and onion.", 20, "beef-burger.jpg"),
    ("Burgers", "Cheeseburger", "Beef patty under melted cheese.", 21, "cheeseburger.jpg"),
    ("Burgers", "Bacon Burger", "Beef, smoky bacon and cheese.", 24, "bacon-burger.jpg"),
    ("Burgers", "Veggie Burger", "Plant-based patty with fresh salad.", 17, "veggie-burger.jpg"),
    ("Chicken", "Fried Chicken", "Golden, hand-breaded and fried to order.", 22, "fried-chicken.jpg"),
    ("Chicken", "Chicken Nuggets", "Tender bites with your choice of dip.", 15, "nuggets.jpg"),
    ("Chicken", "Hot Wings", "Spicy glazed wings with a crunchy skin.", 19, "wings.jpg"),
    ("Chicken", "Chicken Tenders", "Whole strips of juicy chicken breast.", 20, "tenders.jpg"),
    ("Chicken", "Popcorn Chicken", "Bite-size crispy chicken pieces.", 16, "popcorn-chicken.jpg"),
    ("Chicken", "Chicken Wrap", "Chicken strips, salad and sauce in a warm tortilla.", 16, "chicken-wrap.jpg"),
    ("Sides", "French Fries", "Salted and fried until crisp.", 10, "fries.jpg"),
    ("Sides", "Coleslaw", "Fresh cabbage and carrot in a creamy dressing.", 8, "coleslaw.jpg"),
    ("Sides", "Onion Rings", "Thick-cut rings in a crunchy batter.", 11, "onion-rings.jpg"),
    ("Sides", "Corn", "Sweet corn with butter.", 7, "corn.jpg"),
    ("Sides", "Mashed Potatoes", "Creamy mash with gravy.", 9, "mashed-potatoes.jpg"),
    ("Sides", "Potato Wedges", "Seasoned wedges, crisp outside and soft inside.", 12, "wedges.jpg"),
    ("Drinks", "Cola", "Ice-cold fizzy cola.", 7, "cola.jpg"),
    ("Drinks", "Lemon Tea", "Fresh lemon tea, served cold.", 8, "lemon-tea.jpg"),
    ("Drinks", "Orange Juice", "Bright and fresh.", 10, "orange-juice.jpg"),
    ("Drinks", "Milkshake", "Thick and creamy.", 14, "milkshake.jpg"),
    ("Drinks", "Iced Coffee", "Smooth coffee over ice.", 12, "iced-coffee.jpg"),
    ("Drinks", "Lemonade", "Tangy and refreshing.", 9, "lemonade.jpg"),
    ("Desserts", "Brownie", "Rich chocolate brownie.", 11, "brownie.jpg"),
    ("Desserts", "Apple Pie", "Warm pie with a crisp crust.", 9, "apple-pie.jpg"),
    ("Desserts", "Egg Tart", "Flaky pastry with silky custard.", 8, "egg-tart.jpg"),
    ("Desserts", "Cookies", "Baked fresh, soft in the middle.", 6, "cookies.jpg"),
    ("Desserts", "Donut", "Glazed and fluffy.", 7, "donut.jpg"),
    ("Desserts", "Cheesecake", "Creamy slice on a biscuit base.", 15, "cheesecake.jpg"),
    ("Ice Cream", "Vanilla Cone", "Classic soft-serve cone.", 6, "vanilla-cone.jpg"),
    ("Ice Cream", "Chocolate Sundae", "Soft serve with chocolate sauce.", 12, "choc-sundae.jpg"),
    ("Ice Cream", "Strawberry Sundae", "Soft serve with strawberry sauce.", 12, "strawberry-sundae.jpg"),
    ("Ice Cream", "Scoops Cup", "Three scoops in a cup.", 10, "scoops-cup.jpg"),
    ("Ice Cream", "Banana Split", "Banana, ice cream and toppings.", 18, "banana-split.jpg"),
    ("Ice Cream", "Ice Cream Sandwich", "Ice cream between two cookies.", 9, "ice-cream-sandwich.jpg"),
]
OPTIONS = {  # category -> (kind, name, price)
    "Chicken": [("size", "Small", 0), ("size", "Large", 12), ("extra", "Dipping sauce", 2), ("extra", "Extra spicy coating", 0)],
    "Burgers": [("extra", "Extra cheese", 3), ("extra", "Bacon", 5), ("extra", "Extra patty", 8),
                ("remove", "No onion", 0), ("remove", "No sauce", 0), ("remove", "No pickles", 0)],
    "Sides": [("size", "Regular", 0), ("size", "Large", 4), ("extra", "Cheese sauce", 3)],
    "Drinks": [("size", "Regular", 0), ("size", "Large", 3), ("remove", "No ice", 0)],
    "Desserts": [("extra", "Chocolate topping", 2)],
    "Ice Cream": [("extra", "Chocolate topping", 2), ("extra", "Extra scoop", 4)],
}

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(e=None):
    d = g.pop("db", None)
    if d:
        d.close()

def init_db():
    """Create tables and seed demo data on first run (call inside app context)."""
    d = db()
    d.executescript(SCHEMA)
    if d.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
        return
    for n, e, p, r in [("Kitchen Staff", "staff@crispybite.com", "staff123", "staff"),
                       ("Manager", "admin@crispybite.com", "admin123", "admin")]:
        d.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)", (n, e, generate_password_hash(p), r))
    for cat, name, desc, price, img in ITEMS:
        iid = d.execute("INSERT INTO menu_items(category,name,description,price,image) VALUES(?,?,?,?,?)",
                        (cat, name, desc, price, img)).lastrowid
        for kind, oname, op in OPTIONS.get(cat, []):
            d.execute("INSERT INTO item_options(item_id,kind,name,price) VALUES(?,?,?,?)", (iid, kind, oname, op))
    d.executemany("INSERT INTO promo_codes VALUES(?,?)", [("SAVE10", 10), ("WELCOME15", 15)])
    d.commit()
