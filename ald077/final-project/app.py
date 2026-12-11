"""
QuickBite - Food Delivery System (prototype)
Introduction to Software Engineering - Final Project

Three kinds of users:
  * Customer   - browses restaurants, orders, pays (simulated) and tracks the order
  * Restaurant - manages its menu, accepts / rejects orders and updates preparation
  * Rider      - takes delivery jobs, picks up and delivers orders

Order life cycle (state machine):
  PENDING -> ACCEPTED -> PREPARING -> READY -> PICKED_UP -> DELIVERED
  PENDING -> REJECTED   (restaurant says no)
  PENDING -> CANCELLED  (customer cancels before the restaurant accepts)

Run it:   python app.py      then open  http://127.0.0.1:5000
The FR numbers in the comments match the functional requirements in the report.
"""
import os
import re
import subprocess
import sys
import threading
import uuid
import webbrowser
from collections import OrderedDict
from functools import wraps

try:                                   # first run on a new computer: install Flask automatically
    import flask  # noqa: F401
except ImportError:
    print("Installing Flask (only the first time)...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "flask"])

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import db

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-me"),
    DATABASE=os.path.join(app.root_path, "quickbite.db"),
    UPLOAD_FOLDER=os.path.join(app.root_path, "static", "uploads"),
    MAX_CONTENT_LENGTH=4 * 1024 * 1024,      # photos up to 4 MB
)
db.init_app(app)

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------
ROLES = ("customer", "restaurant", "rider")
HOME_FOR_ROLE = {
    "customer": "customer_home",
    "restaurant": "restaurant_dashboard",
    "rider": "rider_dashboard",
}
# category -> (logo emoji, photo)
CATEGORIES = OrderedDict([
    ("Burgers", ("🍔", "img/food/burger.webp")),
    ("Chinese", ("🥟", "img/food/dumplings.webp")),
    ("Pizza", ("🍕", "img/food/pizza.webp")),
    ("Japanese", ("🍣", "img/food/sushi.webp")),
    ("Mexican", ("🌮", "img/food/taco.webp")),
    ("Indian", ("🍛", "img/food/curry.webp")),
    ("Healthy", ("🥗", "img/food/salad.webp")),
])
# Free photos a restaurant can choose for a dish (Unsplash License, see static/img/food/CREDITS.md)
PHOTO_GALLERY = ["img/food/" + n + ".webp" for n in (
    "burger", "sandwich", "fries", "chicken", "pizza", "noodles", "dumplings", "rice",
    "soup", "sushi", "poke", "bowl", "taco", "burrito", "curry", "salad")]
ALLOWED_PHOTO_TYPES = {"jpg", "jpeg", "png", "webp"}

ORDER_STEPS = ["PENDING", "ACCEPTED", "PREPARING", "READY", "PICKED_UP", "DELIVERED"]
ACTIVE_STATUSES = ("PENDING", "ACCEPTED", "PREPARING", "READY", "PICKED_UP")
# status -> (text shown to users, icon, colour style)
STATUS_INFO = {
    "PENDING":   ("Waiting for restaurant", "⏳", "warning"),
    "ACCEPTED":  ("Order accepted", "👍", "info"),
    "PREPARING": ("Preparing your food", "👨‍🍳", "info"),
    "READY":     ("Ready for pickup", "🛍️", "info"),
    "PICKED_UP": ("On the way", "🛵", "primary"),
    "DELIVERED": ("Delivered", "✅", "success"),
    "REJECTED":  ("Rejected by restaurant", "❌", "danger"),
    "CANCELLED": ("Cancelled", "🚫", "muted"),
}

# Restaurant actions: action -> (status required now, new status)
RESTAURANT_ACTIONS = {
    "accept":  ("PENDING", "ACCEPTED"),
    "reject":  ("PENDING", "REJECTED"),
    "prepare": ("ACCEPTED", "PREPARING"),
    "ready":   ("PREPARING", "READY"),
}
RIDER_JOB_STATUSES = ("ACCEPTED", "PREPARING", "READY")   # jobs a rider may take
MAX_ACTIVE_DELIVERIES = 2                                 # business rule BR-3

DECLINED_TEST_CARD = "4000000000000002"   # simulated gateway always declines this card
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

RESTAURANT_SELECT = """
    SELECT r.*,
           COALESCE((SELECT ROUND(AVG(o.rating), 1) FROM orders o
                     WHERE o.restaurant_id = r.id AND o.rating IS NOT NULL),
                    r.base_rating) AS rating
    FROM restaurants r
"""
ORDER_SELECT = """
    SELECT o.*, r.name AS restaurant_name, r.emoji AS restaurant_emoji,
           r.image AS restaurant_image, r.owner_id AS restaurant_owner_id,
           c.name AS customer_name, c.phone AS customer_phone,
           d.name AS rider_name, d.phone AS rider_phone
    FROM orders o
    JOIN restaurants r ON r.id = o.restaurant_id
    JOIN users c ON c.id = o.customer_id
    LEFT JOIN users d ON d.id = o.rider_id
"""


# --------------------------------------------------------------------------
# Helpers used by every page
# --------------------------------------------------------------------------
@app.before_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = db.query("SELECT * FROM users WHERE id = ?", (user_id,), one=True) if user_id else None


def login_required(role=None):
    """Decorator: the page needs a logged-in user, optionally with one role (NFR security)."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash("Please log in first.", "warning")
                return redirect(url_for("login", next=request.path))
            if role and g.user["role"] != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def safe_next(target):
    """Only allow redirects inside this site."""
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


@app.template_filter("img")
def image_url(path):
    """Turn a stored photo path such as 'img/food/burger.webp' into a URL."""
    return url_for("static", filename=path or "img/food/bowl.webp")


# Simple line icons (paths from the open-source Feather icon set, MIT license)
ICONS = {
    "home": '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
    "bag": '<path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/>',
    "receipt": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
    "user": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "menu": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "truck": '<rect x="1" y="3" width="15" height="13"/><polygon points="16 8 20 8 23 11 23 16 16 16 16 8"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/>',
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "back": '<line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/>',
    "pin": '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "star": '<polygon fill="currentColor" stroke="none" points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "plus": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    "minus": '<line x1="5" y1="12" x2="19" y2="12"/>',
    "chevron": '<polyline points="9 18 15 12 9 6"/>',
    "edit": '<path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>',
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "image": '<rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>',
    "card": '<rect x="1" y="4" width="22" height="16" rx="2" ry="2"/><line x1="1" y1="10" x2="23" y2="10"/>',
    "cash": '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01M18 12h.01"/>',
    "power": '<path d="M18.36 6.64a9 9 0 1 1-12.73 0"/><line x1="12" y1="2" x2="12" y2="12"/>',
}


@app.template_global()
def icon(name, size=20, cls=""):
    return Markup(f'<svg class="icon {cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
                  f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
                  f'aria-hidden="true">{ICONS[name]}</svg>')


@app.template_filter("money")
def money(value):
    return f"¥{value:,.2f}"


@app.template_filter("short_time")
def short_time(value):
    # "2026-12-06 17:30:12" -> "12-06 17:30"
    return value[5:16] if value else ""


@app.context_processor
def inject_globals():
    return {
        "STATUS_INFO": STATUS_INFO,
        "ORDER_STEPS": ORDER_STEPS,
        "cart_count": sum(session.get("cart", {}).values()),
    }


@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403, message="You don't have permission to open this page."), 403


@app.errorhandler(413)
def too_large(e):
    flash("That photo is too big. Please choose one under 4 MB.", "error")
    return redirect(request.path)


@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, message="We couldn't find that page."), 404


def set_status(order, new_status):
    """Change an order's status, record it in the history and update the payment."""
    payment = order["payment_status"]
    if new_status in ("REJECTED", "CANCELLED") and payment == "PAID":
        payment = "REFUNDED"                     # simulated refund
    if new_status == "DELIVERED" and order["payment_method"] == "cash":
        payment = "PAID"                         # cash collected by the rider
    db.execute(
        """UPDATE orders SET status = ?, payment_status = ?, updated_at = datetime('now', 'localtime')
           WHERE id = ?""",
        (new_status, payment, order["id"]),
    )
    db.execute("INSERT INTO order_status_history (order_id, status) VALUES (?, ?)",
               (order["id"], new_status))


def items_for_orders(orders):
    """Return {order_id: [items]} for a list of orders, with one query."""
    ids = [o["id"] for o in orders]
    result = {i: [] for i in ids}
    if ids:
        marks = ",".join("?" * len(ids))
        for item in db.query(f"SELECT * FROM order_items WHERE order_id IN ({marks})", ids):
            result[item["order_id"]].append(item)
    return result


# --------------------------------------------------------------------------
# FR1 - Registration, login and logout
# --------------------------------------------------------------------------
@app.route("/")
def index():
    if g.user is None:
        return redirect(url_for("login"))
    return redirect(url_for(HOME_FOR_ROLE[g.user["role"]]))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        email = form.get("email", "").strip().lower()
        phone = form.get("phone", "").strip()
        password = form.get("password", "")
        role = form.get("role", "customer")
        restaurant_name = form.get("restaurant_name", "").strip()
        category = form.get("category", "Chinese")

        errors = []
        if len(name) < 2:
            errors.append("Please enter your name.")
        if not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if role not in ROLES:
            errors.append("Please choose an account type.")
        if role == "restaurant" and len(restaurant_name) < 2:
            errors.append("Please enter your restaurant's name.")
        if not errors and db.query("SELECT id FROM users WHERE email = ?", (email,), one=True):
            errors.append("An account with this email already exists.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("auth/register.html", form=form, categories=CATEGORIES), 400

        user_id = db.execute(
            "INSERT INTO users (name, email, phone, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            (name, email, phone, generate_password_hash(password), role),
        )
        if role == "restaurant":
            if category not in CATEGORIES:
                category = "Chinese"
            emoji, photo = CATEGORIES[category]
            db.execute(
                """INSERT INTO restaurants (owner_id, name, category, description, emoji, image)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, restaurant_name, category, "New on QuickBite", emoji, photo),
            )
        session.clear()
        session["user_id"] = user_id
        flash(f"Welcome to QuickBite, {name}!", "success")
        return redirect(url_for("index"))
    return render_template("auth/register.html", form={}, categories=CATEGORIES)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.query("SELECT * FROM users WHERE email = ?", (email,), one=True)
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Incorrect email or password.", "error")
            return render_template("auth/login.html", email=email), 401
        session.clear()
        session["user_id"] = user["id"]
        return redirect(safe_next(request.args.get("next")) or url_for("index"))
    return render_template("auth/login.html", email="")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("login"))


@app.route("/profile")
@login_required()
def profile():
    stats = {}
    role = g.user["role"]
    if role == "customer":
        row = db.query("""SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS spent FROM orders
                          WHERE customer_id = ? AND status = 'DELIVERED'""", (g.user["id"],), one=True)
        stats = {"Orders delivered": row["n"], "Total spent": money(row["spent"])}
    elif role == "restaurant":
        r = db.query("SELECT * FROM restaurants WHERE owner_id = ?", (g.user["id"],), one=True)
        row = db.query("""SELECT COUNT(*) AS n, COALESCE(SUM(subtotal), 0) AS sales FROM orders
                          WHERE restaurant_id = ? AND status = 'DELIVERED'""", (r["id"],), one=True)
        stats = {"Restaurant": r["name"], "Orders completed": row["n"], "Total sales": money(row["sales"])}
    else:
        row = db.query("""SELECT COUNT(*) AS n, COALESCE(SUM(delivery_fee), 0) AS earned FROM orders
                          WHERE rider_id = ? AND status = 'DELIVERED'""", (g.user["id"],), one=True)
        stats = {"Deliveries": row["n"], "Total earnings": money(row["earned"])}
    return render_template("profile.html", stats=stats)


# --------------------------------------------------------------------------
# FR2 - Browse and search restaurants (customer)
# --------------------------------------------------------------------------
@app.route("/home")
@login_required("customer")
def customer_home():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    sql = RESTAURANT_SELECT + " WHERE 1 = 1"
    args = []
    if q:
        like = f"%{q}%"
        sql += """ AND (r.name LIKE ? OR r.category LIKE ?
                   OR r.id IN (SELECT restaurant_id FROM menu_items WHERE name LIKE ?))"""
        args += [like, like, like]
    if category in CATEGORIES:
        sql += " AND r.category = ?"
        args.append(category)
    sql += " ORDER BY r.is_open DESC, rating DESC"
    restaurants = db.query(sql, args)

    active = db.query(ORDER_SELECT + f""" WHERE o.customer_id = ? AND o.status IN
                      ({",".join("?" * len(ACTIVE_STATUSES))}) ORDER BY o.created_at DESC LIMIT 1""",
                      (g.user["id"], *ACTIVE_STATUSES), one=True)
    # "Popular right now": most ordered dishes from open restaurants
    popular = db.query("""
        SELECT m.*, r.name AS restaurant_name,
               (SELECT COALESCE(SUM(quantity), 0) FROM order_items WHERE menu_item_id = m.id) AS sold
        FROM menu_items m JOIN restaurants r ON r.id = m.restaurant_id
        WHERE r.is_open = 1 AND m.is_available = 1
        ORDER BY sold DESC, m.price DESC LIMIT 8""") if not (q or category) else []
    return render_template("customer/home.html", restaurants=restaurants, q=q, popular=popular,
                           category=category, categories=CATEGORIES, active_order=active)


@app.route("/restaurants/<int:rid>")
@login_required("customer")
def restaurant_page(rid):
    restaurant = db.query(RESTAURANT_SELECT + " WHERE r.id = ?", (rid,), one=True)
    if restaurant is None:
        abort(404)
    items = db.query("SELECT * FROM menu_items WHERE restaurant_id = ? ORDER BY id", (rid,))
    menu = OrderedDict()
    for item in items:
        menu.setdefault(item["category"], []).append(item)
    _, lines, subtotal = cart_details()
    in_this_cart = session.get("cart_restaurant") == rid
    return render_template("customer/restaurant.html", restaurant=restaurant, menu=menu,
                           cart=get_cart() if in_this_cart else {},
                           cart_subtotal=subtotal if in_this_cart else 0)


# --------------------------------------------------------------------------
# FR3 - Shopping cart (kept in the session; one restaurant per cart)
# --------------------------------------------------------------------------
def get_cart():
    return {int(k): v for k, v in session.get("cart", {}).items()}


def save_cart(cart, restaurant_id):
    session["cart"] = {str(k): v for k, v in cart.items() if v > 0}
    session["cart_restaurant"] = restaurant_id if session["cart"] else None


def cart_details():
    """Return (restaurant, lines, subtotal) for the current cart."""
    cart = get_cart()
    if not cart:
        return None, [], 0
    marks = ",".join("?" * len(cart))
    rows = db.query(f"SELECT * FROM menu_items WHERE id IN ({marks})", list(cart))
    lines = [{"item": r, "qty": cart[r["id"]], "line_total": r["price"] * cart[r["id"]]} for r in rows]
    subtotal = sum(line["line_total"] for line in lines)
    restaurant = db.query(RESTAURANT_SELECT + " WHERE r.id = ?", (session.get("cart_restaurant"),), one=True)
    return restaurant, lines, subtotal


@app.post("/cart/add")
@login_required("customer")
def cart_add():
    item = db.query("SELECT * FROM menu_items WHERE id = ?", (request.form.get("item_id", type=int),), one=True)
    if item is None:
        abort(404)
    back = url_for("restaurant_page", rid=item["restaurant_id"]) + f"#item-{item['id']}"
    if not item["is_available"]:
        flash(f"Sorry, {item['name']} is sold out.", "warning")
        return redirect(back)
    cart = get_cart()
    if cart and session.get("cart_restaurant") != item["restaurant_id"]:
        cart = {}
        flash("Your cart had items from another restaurant, so it was cleared.", "warning")
    cart[item["id"]] = cart.get(item["id"], 0) + 1
    save_cart(cart, item["restaurant_id"])
    if request.form.get("next"):
        flash(f"Added {item['name']} to your cart.", "success")
    return redirect(safe_next(request.form.get("next")) or back)


@app.post("/cart/update")
@login_required("customer")
def cart_update():
    item_id = request.form.get("item_id", type=int)
    action = request.form.get("action")
    cart = get_cart()
    if item_id in cart:
        if action == "inc":
            cart[item_id] += 1
        elif action == "dec":
            cart[item_id] -= 1
        elif action == "remove":
            cart[item_id] = 0
    save_cart(cart, session.get("cart_restaurant"))
    return redirect(safe_next(request.form.get("next")) or url_for("cart"))


@app.route("/cart")
@login_required("customer")
def cart():
    restaurant, lines, subtotal = cart_details()
    return render_template("customer/cart.html", restaurant=restaurant, lines=lines, subtotal=subtotal)


# --------------------------------------------------------------------------
# FR4 - Checkout and simulated payment
# --------------------------------------------------------------------------
def simulate_payment(card_number, amount):
    """Fake payment gateway: no real money moves.
    Card 4000 0000 0000 0002 is always declined, so we can demonstrate the failure path."""
    if len(card_number) != 16:
        return False, "Card number must have 16 digits."
    if card_number == DECLINED_TEST_CARD:
        return False, "Payment declined by the bank. Please use another card or pay cash."
    return True, f"Payment of {money(amount)} approved."


@app.route("/checkout", methods=["GET", "POST"])
@login_required("customer")
def checkout():
    restaurant, lines, subtotal = cart_details()
    if not lines:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("customer_home"))
    total = subtotal + restaurant["delivery_fee"]

    if request.method == "POST":
        address = request.form.get("address", "").strip()
        note = request.form.get("note", "").strip()
        method = request.form.get("payment_method")
        card = re.sub(r"\D", "", request.form.get("card_number", ""))

        errors = []
        if len(address) < 5:
            errors.append("Please enter your delivery address.")
        if not restaurant["is_open"]:
            errors.append("Sorry, this restaurant is closed right now.")
        if subtotal < restaurant["min_order"]:
            errors.append(f"The minimum order for this restaurant is {money(restaurant['min_order'])}.")
        if any(not line["item"]["is_available"] for line in lines):
            errors.append("Some items in your cart are sold out. Please remove them.")
        if method not in ("card", "cash"):
            errors.append("Please choose a payment method.")
        if not errors and method == "card":
            ok, message = simulate_payment(card, total)
            if not ok:
                errors.append(message)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("customer/checkout.html", restaurant=restaurant, lines=lines,
                                   subtotal=subtotal, total=total, form=request.form), 400

        conn = db.get_db()
        cur = conn.execute(
            """INSERT INTO orders (customer_id, restaurant_id, address, note, subtotal, delivery_fee,
                                   total, payment_method, payment_status, card_last4)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (g.user["id"], restaurant["id"], address, note, subtotal, restaurant["delivery_fee"], total,
             method, "PAID" if method == "card" else "UNPAID", card[-4:] if method == "card" else None),
        )
        order_id = cur.lastrowid
        for line in lines:
            item = line["item"]
            conn.execute(
                """INSERT INTO order_items (order_id, menu_item_id, name, image, price, quantity)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (order_id, item["id"], item["name"], item["image"], item["price"], line["qty"]),
            )
        conn.execute("INSERT INTO order_status_history (order_id, status) VALUES (?, 'PENDING')", (order_id,))
        conn.commit()                         # everything is saved together, or nothing is
        save_cart({}, None)
        flash("Order placed! The restaurant will confirm it shortly.", "success")
        return redirect(url_for("order_detail", oid=order_id))

    last = db.query("SELECT address FROM orders WHERE customer_id = ? ORDER BY id DESC LIMIT 1",
                    (g.user["id"],), one=True)
    form = {"address": last["address"] if last else "", "payment_method": "card"}
    return render_template("customer/checkout.html", restaurant=restaurant, lines=lines,
                           subtotal=subtotal, total=total, form=form)


# --------------------------------------------------------------------------
# FR9 / FR10 - Orders: list, track, cancel, rate
# --------------------------------------------------------------------------
@app.route("/orders")
@login_required("customer")
def my_orders():
    orders = db.query(ORDER_SELECT + " WHERE o.customer_id = ? ORDER BY o.created_at DESC", (g.user["id"],))
    active = [o for o in orders if o["status"] in ACTIVE_STATUSES]
    past = [o for o in orders if o["status"] not in ACTIVE_STATUSES]
    return render_template("customer/orders.html", active=active, past=past, items=items_for_orders(orders))


def get_order_for_current_user(oid):
    """Load an order, but only if the logged-in user is allowed to see it."""
    order = db.query(ORDER_SELECT + " WHERE o.id = ?", (oid,), one=True)
    if order is None:
        abort(404)
    uid, role = g.user["id"], g.user["role"]
    allowed = (
        (role == "customer" and order["customer_id"] == uid)
        or (role == "restaurant" and order["restaurant_owner_id"] == uid)
        or (role == "rider" and (order["rider_id"] == uid
                                 or (order["rider_id"] is None and order["status"] in RIDER_JOB_STATUSES)))
    )
    if not allowed:
        abort(403)
    return order


@app.route("/orders/<int:oid>")
@login_required()
def order_detail(oid):
    order = get_order_for_current_user(oid)
    items = db.query("SELECT * FROM order_items WHERE order_id = ?", (oid,))
    history = {h["status"]: h["changed_at"] for h in
               db.query("SELECT * FROM order_status_history WHERE order_id = ? ORDER BY id", (oid,))}
    return render_template("order_detail.html", order=order, items=items, history=history,
                           restaurant_actions=RESTAURANT_ACTIONS)


@app.post("/orders/<int:oid>/cancel")
@login_required("customer")
def cancel_order(oid):
    order = get_order_for_current_user(oid)
    if order["status"] != "PENDING":
        flash("This order can't be cancelled because the restaurant has already accepted it.", "warning")
    else:
        set_status(order, "CANCELLED")
        flash("Your order was cancelled." + (" The payment was refunded." if order["payment_status"] == "PAID" else ""), "info")
    return redirect(url_for("order_detail", oid=oid))


@app.post("/orders/<int:oid>/rate")
@login_required("customer")
def rate_order(oid):
    order = get_order_for_current_user(oid)
    rating = request.form.get("rating", type=int)
    if order["status"] != "DELIVERED" or order["rating"] is not None:
        flash("This order can't be rated.", "warning")
    elif rating not in (1, 2, 3, 4, 5):
        flash("Please choose from 1 to 5 stars.", "error")
    else:
        db.execute("UPDATE orders SET rating = ?, review = ? WHERE id = ?",
                   (rating, request.form.get("review", "").strip()[:300], oid))
        flash("Thanks for your feedback!", "success")
    return redirect(url_for("order_detail", oid=oid))


# --------------------------------------------------------------------------
# FR5 / FR6 - Restaurant: handle orders and manage the menu
# --------------------------------------------------------------------------
def my_restaurant():
    r = db.query("SELECT * FROM restaurants WHERE owner_id = ?", (g.user["id"],), one=True)
    if r is None:
        abort(404)
    return r


@app.route("/restaurant/orders")
@login_required("restaurant")
def restaurant_dashboard():
    r = my_restaurant()
    orders = db.query(ORDER_SELECT + " WHERE o.restaurant_id = ? ORDER BY o.created_at DESC", (r["id"],))
    new = [o for o in orders if o["status"] == "PENDING"]
    in_progress = [o for o in orders if o["status"] in ("ACCEPTED", "PREPARING", "READY", "PICKED_UP")]
    finished = [o for o in orders if o["status"] not in ACTIVE_STATUSES][:10]
    today = db.query("""SELECT COUNT(*) AS n, COALESCE(SUM(subtotal), 0) AS sales FROM orders
                        WHERE restaurant_id = ? AND status = 'DELIVERED'
                        AND date(created_at) = date('now', 'localtime')""", (r["id"],), one=True)
    return render_template("restaurant/dashboard.html", restaurant=r, new=new, in_progress=in_progress,
                           finished=finished, items=items_for_orders(orders), today=today)


@app.post("/restaurant/orders/<int:oid>/<action>")
@login_required("restaurant")
def restaurant_order_action(oid, action):
    if action not in RESTAURANT_ACTIONS:
        abort(404)
    r = my_restaurant()
    order = db.query("SELECT * FROM orders WHERE id = ? AND restaurant_id = ?", (oid, r["id"]), one=True)
    if order is None:
        abort(404)
    required, new_status = RESTAURANT_ACTIONS[action]
    if order["status"] != required:
        flash(f"Order #{oid} can't be changed that way any more.", "warning")
    else:
        set_status(order, new_status)
        flash(f"Order #{oid}: {STATUS_INFO[new_status][0]}.", "success")
    return redirect(safe_next(request.form.get("next")) or url_for("restaurant_dashboard"))


@app.post("/restaurant/toggle-open")
@login_required("restaurant")
def restaurant_toggle_open():
    r = my_restaurant()
    db.execute("UPDATE restaurants SET is_open = ? WHERE id = ?", (0 if r["is_open"] else 1, r["id"]))
    flash("Your restaurant is now " + ("closed." if r["is_open"] else "open for orders."), "info")
    return redirect(safe_next(request.form.get("next")) or url_for("restaurant_dashboard"))


@app.route("/restaurant/menu")
@login_required("restaurant")
def restaurant_menu():
    r = my_restaurant()
    items = db.query("SELECT * FROM menu_items WHERE restaurant_id = ? ORDER BY id", (r["id"],))
    menu = OrderedDict()
    for item in items:
        menu.setdefault(item["category"], []).append(item)
    return render_template("restaurant/menu.html", restaurant=r, menu=menu)


def save_uploaded_photo(file):
    """Save a dish photo uploaded by a restaurant. Returns (path, error)."""
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_PHOTO_TYPES:
        return None, "Photo must be a JPG, PNG or WEBP image."
    name = f"{uuid.uuid4().hex[:12]}_{secure_filename(file.filename)}"
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    file.save(os.path.join(app.config["UPLOAD_FOLDER"], name))
    return "uploads/" + name, None


def read_menu_form(current_image=None):
    form = request.form
    data = {
        "name": form.get("name", "").strip(),
        "description": form.get("description", "").strip(),
        "price": form.get("price", type=float),
        "category": form.get("category", "").strip() or "Mains",
        "image": form.get("image") if form.get("image") in PHOTO_GALLERY else (current_image or PHOTO_GALLERY[0]),
        "is_available": 1 if form.get("is_available") else 0,
    }
    errors = []
    if len(data["name"]) < 2:
        errors.append("Please enter the dish name.")
    if data["price"] is None or data["price"] <= 0:
        errors.append("Price must be a number greater than 0.")
    upload = request.files.get("photo")
    if not errors and upload and upload.filename:
        path, error = save_uploaded_photo(upload)
        if error:
            errors.append(error)
        else:
            data["image"] = path
    return data, errors


@app.route("/restaurant/menu/new", methods=["GET", "POST"])
@login_required("restaurant")
def menu_new():
    r = my_restaurant()
    if request.method == "POST":
        data, errors = read_menu_form()
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("restaurant/menu_form.html", item=request.form, gallery=PHOTO_GALLERY, is_new=True), 400
        db.execute(
            """INSERT INTO menu_items (restaurant_id, name, description, price, category, image, is_available)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (r["id"], data["name"], data["description"], data["price"], data["category"],
             data["image"], data["is_available"]),
        )
        flash(f"{data['name']} was added to your menu.", "success")
        return redirect(url_for("restaurant_menu"))
    return render_template("restaurant/menu_form.html", item={"is_available": 1, "image": PHOTO_GALLERY[0]},
                           gallery=PHOTO_GALLERY, is_new=True)


@app.route("/restaurant/menu/<int:item_id>/edit", methods=["GET", "POST"])
@login_required("restaurant")
def menu_edit(item_id):
    r = my_restaurant()
    item = db.query("SELECT * FROM menu_items WHERE id = ? AND restaurant_id = ?", (item_id, r["id"]), one=True)
    if item is None:
        abort(404)
    if request.method == "POST":
        data, errors = read_menu_form(current_image=item["image"])
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("restaurant/menu_form.html", item=request.form, gallery=PHOTO_GALLERY,
                                   is_new=False, item_id=item_id, current_image=item["image"]), 400
        db.execute(
            """UPDATE menu_items SET name = ?, description = ?, price = ?, category = ?, image = ?,
               is_available = ? WHERE id = ?""",
            (data["name"], data["description"], data["price"], data["category"], data["image"],
             data["is_available"], item_id),
        )
        flash(f"{data['name']} was updated.", "success")
        return redirect(url_for("restaurant_menu"))
    return render_template("restaurant/menu_form.html", item=item, gallery=PHOTO_GALLERY, is_new=False,
                           item_id=item_id, current_image=item["image"])


@app.post("/restaurant/menu/<int:item_id>/toggle")
@login_required("restaurant")
def menu_toggle(item_id):
    r = my_restaurant()
    db.execute("UPDATE menu_items SET is_available = 1 - is_available WHERE id = ? AND restaurant_id = ?",
               (item_id, r["id"]))
    return redirect(url_for("restaurant_menu") + f"#item-{item_id}")


@app.post("/restaurant/menu/<int:item_id>/delete")
@login_required("restaurant")
def menu_delete(item_id):
    r = my_restaurant()
    db.execute("DELETE FROM menu_items WHERE id = ? AND restaurant_id = ?", (item_id, r["id"]))
    flash("The dish was deleted.", "info")
    return redirect(url_for("restaurant_menu"))


# --------------------------------------------------------------------------
# FR7 / FR8 - Rider: take jobs, pick up and deliver
# --------------------------------------------------------------------------
@app.route("/rider/jobs")
@login_required("rider")
def rider_dashboard():
    marks = ",".join("?" * len(RIDER_JOB_STATUSES))
    available = db.query(ORDER_SELECT + f""" WHERE o.rider_id IS NULL AND o.status IN ({marks})
                         ORDER BY o.created_at""", RIDER_JOB_STATUSES)
    mine = db.query(ORDER_SELECT + """ WHERE o.rider_id = ? AND o.status IN
                    ('ACCEPTED', 'PREPARING', 'READY', 'PICKED_UP') ORDER BY o.created_at""", (g.user["id"],))
    done = db.query(ORDER_SELECT + """ WHERE o.rider_id = ? AND o.status = 'DELIVERED'
                    ORDER BY o.updated_at DESC LIMIT 10""", (g.user["id"],))
    earnings = db.query("""SELECT COUNT(*) AS n, COALESCE(SUM(delivery_fee), 0) AS total FROM orders
                           WHERE rider_id = ? AND status = 'DELIVERED'""", (g.user["id"],), one=True)
    return render_template("rider/dashboard.html", available=available, mine=mine, done=done,
                           earnings=earnings, items=items_for_orders(list(available) + list(mine)),
                           max_active=MAX_ACTIVE_DELIVERIES)


@app.post("/rider/orders/<int:oid>/take")
@login_required("rider")
def rider_take(oid):
    active = db.query("""SELECT COUNT(*) AS n FROM orders WHERE rider_id = ?
                         AND status IN ('ACCEPTED', 'PREPARING', 'READY', 'PICKED_UP')""",
                      (g.user["id"],), one=True)["n"]
    if active >= MAX_ACTIVE_DELIVERIES:
        flash(f"You can carry at most {MAX_ACTIVE_DELIVERIES} orders at the same time.", "warning")
        return redirect(url_for("rider_dashboard"))
    # Only succeeds if no other rider took the job first (safe when two riders click together).
    conn = db.get_db()
    cur = conn.execute(
        f"""UPDATE orders SET rider_id = ?, updated_at = datetime('now', 'localtime')
            WHERE id = ? AND rider_id IS NULL AND status IN ({",".join("?" * len(RIDER_JOB_STATUSES))})""",
        (g.user["id"], oid, *RIDER_JOB_STATUSES),
    )
    conn.commit()
    if cur.rowcount == 1:
        flash(f"Job #{oid} is yours. Head to the restaurant!", "success")
    else:
        flash("Sorry, another rider already took this job.", "warning")
    return redirect(url_for("rider_dashboard"))


@app.post("/rider/orders/<int:oid>/<action>")
@login_required("rider")
def rider_order_action(oid, action):
    steps = {"pickup": ("READY", "PICKED_UP"), "deliver": ("PICKED_UP", "DELIVERED")}
    if action not in steps:
        abort(404)
    order = db.query("SELECT * FROM orders WHERE id = ? AND rider_id = ?", (oid, g.user["id"]), one=True)
    if order is None:
        abort(404)
    required, new_status = steps[action]
    if order["status"] != required:
        msg = "The food isn't ready yet. Please wait for the restaurant." if action == "pickup" \
            else "You need to pick up the order first."
        flash(msg, "warning")
    else:
        set_status(order, new_status)
        flash(f"Order #{oid}: {STATUS_INFO[new_status][0]}.", "success")
    return redirect(safe_next(request.form.get("next")) or url_for("rider_dashboard"))


# --------------------------------------------------------------------------
if __name__ == "__main__":
    with app.app_context():
        if not db.schema_is_current():          # new install, or an old database version
            db.init_db()
            print("Created quickbite.db with demo data.")
    if not os.environ.get("WERKZEUG_RUN_MAIN"):            # open the browser once, not on every reload
        threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    print("QuickBite is running at http://127.0.0.1:5000  (press Ctrl+C to stop)")
    app.run(debug=True)
