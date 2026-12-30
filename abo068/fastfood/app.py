"""Campus Crunch - modern food ordering system built with Flask.

This version extends the original prototype with customer accounts, role-based
access control, order history/reordering, customer cancellation, admin menu
management and an admin sales dashboard. The existing cart drawer, checkout,
tracking and staff workflow are preserved.
"""

import hmac
import math
import os
import re
import secrets
import sqlite3
import uuid
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from seed import DB_PATH, initialize_database

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "static" / "img"
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "dev-secret-key-change-before-deploying"
)
app.config["DATABASE"] = str(DB_PATH)
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024  # 4 MB upload limit

CURRENCY = os.environ.get("CURRENCY", "CNY").strip() or "CNY"
DELIVERY_FEE = 8.0
FREE_DELIVERY_THRESHOLD = 60.0
TAX_RATE = 0.16
PROMO_CODES = {"SAVE10": 10}
MAX_ITEM_QUANTITY = 20
MAX_NOTE_LENGTH = 200

SIZE_OPTIONS = {"Medium": 0.0, "Large": 8.0}
EXTRAS = {
    "Burgers": [
        ("Extra cheese", 4),
        ("Extra patty", 10),
        ("Extra sauce", 2),
        ("No onions", 0),
    ],
    "Pizza": [
        ("Extra cheese", 6),
        ("Extra toppings", 8),
        ("Stuffed crust", 10),
    ],
    "Deals": [
        ("Extra fries", 6),
        ("Extra drink", 4),
        ("Extra sauce", 2),
    ],
    "Sides": [
        ("Extra dip", 2),
        ("Large portion", 6),
    ],
    "Grill": [
        ("Extra chutney", 1),
        ("Extra naan", 3),
        ("Make it spicy", 0),
    ],
    "Drinks": [
        ("Extra ice", 0),
        ("Add lemon", 1),
    ],
    "Desserts": [
        ("Extra chocolate sauce", 2),
        ("Extra scoop", 4),
    ],
}

CATEGORY_ORDER = (
    "Popular", "Burgers", "Pizza", "Deals",
    "Sides", "Grill", "Drinks", "Desserts",
)
CATEGORY_META = {
    "Popular": {"icon": "🔥", "subtitle": "Most ordered this week"},
    "Burgers": {"icon": "🍔", "subtitle": "Smashed fresh to order"},
    "Pizza": {"icon": "🍕", "subtitle": "Stone-baked and loaded"},
    "Deals": {"icon": "🎉", "subtitle": "Bigger boxes, better prices"},
    "Sides": {"icon": "🍟", "subtitle": "The supporting cast"},
    "Grill": {"icon": "🔥", "subtitle": "Charcoal-fired favourites"},
    "Drinks": {"icon": "🥤", "subtitle": "Ice-cold refreshment"},
    "Desserts": {"icon": "🍫", "subtitle": "Save room for something sweet"},
}
ADMIN_CATEGORIES = tuple(category for category in CATEGORY_ORDER if category != "Popular")

STATUS_STEPS = ("Received", "Preparing", "Ready", "Completed")
NEXT_STATUS = {
    "Received": "Preparing",
    "Preparing": "Ready",
    "Ready": "Completed",
}
ACTIVE_STATUSES = ("Received", "Preparing", "Ready")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")

if not DB_PATH.exists():
    initialize_database(DB_PATH)


# ---------------------------------------------------------------------------
# CSRF protection
# ---------------------------------------------------------------------------

def get_csrf_token():
    """Create one unpredictable token per browser session."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


@app.before_request
def csrf_protect():
    """Verify the token on every state-changing request.

    Normal HTML forms send the hidden csrf_token field. The small
    static/js/csrf-fetch.js wrapper adds X-CSRF-Token to every fetch request.
    """
    if request.endpoint == "static":
        return None

    token = get_csrf_token()
    if request.method in ("POST", "PATCH", "DELETE"):
        submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not submitted or not hmac.compare_digest(token, submitted):
            message = "Invalid or missing CSRF token. Refresh the page and try again."
            if request.path.startswith("/api/") or request.is_json:
                return jsonify({"error": message}), 400
            abort(400)
    return None


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db():
    """Return one SQLite connection for the current request."""
    if "db" not in g:
        connection = sqlite3.connect(app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


# ---------------------------------------------------------------------------
# Account helpers and access decorators
# ---------------------------------------------------------------------------

def get_current_user():
    """Load the logged-in user from the database, cached per request."""
    if "current_user" not in g:
        user_id = session.get("user_id")
        if not user_id:
            g.current_user = None
        else:
            g.current_user = get_db().execute(
                "SELECT id, username, email, role FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if g.current_user is None:
                session.pop("user_id", None)
                session.pop("username", None)
                session.pop("role", None)
    return g.current_user


def login_account(user):
    """Store the account identity in the signed Flask session."""
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]


def logout_account():
    """Remove login keys but keep the guest cart and CSRF token."""
    for key in ("user_id", "username", "role", "staff_id", "staff_username", "staff_role"):
        session.pop(key, None)


def safe_next_url(value):
    """Only allow relative internal redirect targets."""
    if isinstance(value, str) and value.startswith("/") and not value.startswith("//"):
        return value
    return None


def login_required(view):
    """Require any logged-in account (customer, staff or admin)."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if get_current_user() is None:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)
    return wrapped_view


def role_required(required_role):
    """Require a role. Admins are automatically allowed on staff routes."""
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            user = get_current_user()
            if user is None:
                flash("Please log in to continue.", "error")
                login_endpoint = "staff_login" if required_role in ("staff", "admin") else "login"
                return redirect(url_for(login_endpoint, next=request.full_path.rstrip("?")))

            allowed = user["role"] == required_role
            if required_role == "staff" and user["role"] == "admin":
                allowed = True
            if not allowed:
                abort(403)
            return view(*args, **kwargs)
        return wrapped_view
    return decorator


# ---------------------------------------------------------------------------
# Formatting and cart helpers
# ---------------------------------------------------------------------------

def format_money(value):
    amount = Decimal(str(value or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"{CURRENCY} {int(amount):,}"


@app.template_filter("money")
def money_filter(value):
    return format_money(value)


def current_order_type():
    value = session.get("order_type", "delivery")
    return value if value in ("delivery", "pickup") else "delivery"


def current_promo():
    code = session.get("promo_code")
    return code if code in PROMO_CODES else None


def get_kitchen_note():
    note = session.get("kitchen_note", "")
    return note if isinstance(note, str) else ""


def wants_cutlery():
    return session.get("cutlery", True) is not False


def get_cart():
    cart = session.get("cart", [])
    return cart if isinstance(cart, list) else []


def save_cart(cart):
    session["cart"] = cart


def get_cart_quantity():
    return sum(
        entry.get("quantity", 0)
        for entry in get_cart()
        if isinstance(entry, dict)
        and isinstance(entry.get("quantity"), int)
        and entry["quantity"] > 0
    )


def normalise_extras(category, extras):
    """Keep only extras that belong to this category; remove duplicates."""
    allowed = {name for name, _price in EXTRAS.get(category, [])}
    if not isinstance(extras, list):
        return []
    return [name for name in extras if name in allowed]


def get_cart_lines():
    """Resolve cart ids against current menu data and calculate line prices."""
    cart = get_cart()
    menu_ids = sorted({
        entry.get("menu_item_id")
        for entry in cart
        if isinstance(entry, dict)
        and isinstance(entry.get("menu_item_id"), int)
    })

    menu_by_id = {}
    if menu_ids:
        placeholders = ", ".join("?" for _ in menu_ids)
        rows = get_db().execute(
            f"""
            SELECT id, name, category, description, price, old_price, image,
                   emoji, badge
            FROM menu_items
            WHERE available = 1 AND id IN ({placeholders})
            """,
            menu_ids,
        ).fetchall()
        menu_by_id = {row["id"]: row for row in rows}

    lines = []
    changed = False

    for position, entry in enumerate(cart):
        if not isinstance(entry, dict):
            continue
        item_id = entry.get("menu_item_id")
        quantity = entry.get("quantity")
        if item_id not in menu_by_id:
            continue
        if not isinstance(quantity, int) or not 1 <= quantity <= MAX_ITEM_QUANTITY:
            continue

        line_id = entry.get("line_id")
        if not isinstance(line_id, str) or not line_id:
            line_id = uuid.uuid4().hex
            entry["line_id"] = line_id
            changed = True

        item = menu_by_id[item_id]
        size = entry.get("size", "Medium")
        if size not in SIZE_OPTIONS:
            size = "Medium"
            entry["size"] = size
            changed = True

        allowed = {name: price for name, price in EXTRAS.get(item["category"], [])}
        raw_extras = entry.get("extras", [])
        if not isinstance(raw_extras, list):
            raw_extras = []
            changed = True
        extras = []
        for name in raw_extras:
            if isinstance(name, str) and name in allowed and name not in extras:
                extras.append(name)
        if extras != raw_extras:
            entry["extras"] = extras
            changed = True

        extra_total = sum(allowed[name] for name in extras)
        unit_price = round(float(item["price"]) + SIZE_OPTIONS[size] + extra_total, 2)
        option_text = " · ".join([size] + extras)

        lines.append({
            "position": position,
            "line_id": line_id,
            "menu_item_id": item_id,
            "name": item["name"],
            "category": item["category"],
            "description": item["description"],
            "image": item["image"],
            "emoji": item["emoji"],
            "size": size,
            "extras": extras,
            "option_text": option_text,
            "customisation": option_text,
            "quantity": quantity,
            "unit_price": unit_price,
            "line_total": round(unit_price * quantity, 2),
        })

    if changed:
        save_cart(cart)
    return lines


def calculate_totals(lines, order_type=None, promo_code=None):
    if order_type not in ("pickup", "delivery"):
        order_type = current_order_type()
    if promo_code is None:
        promo_code = current_promo()

    subtotal = round(sum(line["line_total"] for line in lines), 2)
    percent = PROMO_CODES.get(promo_code, 0)
    discount = round(subtotal * percent / 100, 2) if percent else 0.0

    delivery = 0.0
    if lines and order_type == "delivery" and subtotal < FREE_DELIVERY_THRESHOLD:
        delivery = DELIVERY_FEE

    tax = round((subtotal - discount) * TAX_RATE, 2)
    total = round(subtotal - discount + delivery + tax, 2)

    return {
        "subtotal": subtotal,
        "discount": discount,
        "delivery_fee": delivery,
        "tax": tax,
        "total": total,
        "promo_code": promo_code,
        "promo_percent": percent,
        "order_type": order_type,
        "free_delivery": bool(
            lines and (order_type == "pickup" or subtotal >= FREE_DELIVERY_THRESHOLD)
        ),
        "free_delivery_threshold": FREE_DELIVERY_THRESHOLD,
        "delivery_fee_standard": DELIVERY_FEE,
        "tax_rate": TAX_RATE,
    }


def serialize_item(row):
    image = url_for("static", filename=row["image"]) if row["image"] else ""
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "description": row["description"],
        "price": row["price"],
        "price_display": format_money(row["price"]),
        "old_price": row["old_price"],
        "old_price_display": format_money(row["old_price"]) if row["old_price"] else None,
        "image": image,
        "emoji": row["emoji"],
        "badge": row["badge"],
        "is_popular": bool(row["is_popular"]),
        "sizes": [
            {"name": name, "extra": extra, "extra_display": format_money(extra)}
            for name, extra in SIZE_OPTIONS.items()
        ],
        "extras": [
            {"name": name, "price": price, "price_display": format_money(price)}
            for name, price in EXTRAS.get(row["category"], [])
        ],
    }


def get_upsells(exclude_ids=None, limit=2):
    exclude_ids = set(exclude_ids or [])
    rows = get_db().execute(
        """
        SELECT * FROM menu_items
        WHERE available = 1 AND category IN ('Sides', 'Drinks')
        ORDER BY is_popular DESC, id
        LIMIT 6
        """
    ).fetchall()
    chosen = [row for row in rows if row["id"] not in exclude_ids][:limit]
    if len(chosen) < limit:
        chosen += [
            row for row in rows
            if row["id"] not in {item["id"] for item in chosen}
        ][: limit - len(chosen)]
    return [serialize_item(row) for row in chosen]


def cart_payload(message=None):
    lines = get_cart_lines()
    order_type = current_order_type()
    promo_code = current_promo()
    totals = calculate_totals(lines, order_type, promo_code)

    payload = {
        "items": [
            {
                **line,
                "image_url": url_for("static", filename=line["image"]) if line["image"] else "",
                "unit_price_display": format_money(line["unit_price"]),
                "line_total_display": format_money(line["line_total"]),
            }
            for line in lines
        ],
        "item_ids": sorted({line["menu_item_id"] for line in lines}),
        "count": sum(line["quantity"] for line in lines),
        "currency": CURRENCY,
        "order_type": order_type,
        "promo": (
            {"code": promo_code, "percent": PROMO_CODES[promo_code]}
            if promo_code else None
        ),
        "kitchen_note": get_kitchen_note(),
        "cutlery": wants_cutlery(),
        "totals": totals,
        "upsells": get_upsells({line["menu_item_id"] for line in lines}),
    }
    if message:
        payload["message"] = message
    return payload


def add_cart_entry(item, quantity, size, extras):
    """Merge an item into the session cart. Raises ValueError at the limit."""
    extras = sorted(set(normalise_extras(item["category"], extras)))
    cart = get_cart()
    for entry in cart:
        if (
            isinstance(entry, dict)
            and entry.get("menu_item_id") == item["id"]
            and entry.get("size") == size
            and sorted(entry.get("extras", [])) == extras
        ):
            existing = entry.get("quantity", 0)
            if not isinstance(existing, int):
                existing = 0
            if existing + quantity > MAX_ITEM_QUANTITY:
                raise ValueError(f"You can order at most {MAX_ITEM_QUANTITY} of one item.")
            entry["quantity"] = existing + quantity
            save_cart(cart)
            return
    cart.append({
        "line_id": uuid.uuid4().hex,
        "menu_item_id": item["id"],
        "quantity": quantity,
        "size": size,
        "extras": extras,
    })
    save_cart(cart)


def parse_customisation(text, category):
    """Read old/new order customisation text back into size and extras."""
    text = text or ""
    size = "Medium"
    extras = []
    if text.startswith("Size: "):
        size_text = text[6:].split("|", 1)[0].strip()
        if size_text in SIZE_OPTIONS:
            size = size_text
    else:
        parts = [part.strip() for part in text.split("·") if part.strip()]
        if parts and parts[0] in SIZE_OPTIONS:
            size = parts[0]
            extras = parts[1:]
    return size, normalise_extras(category, extras)


# ---------------------------------------------------------------------------
# Order helpers
# ---------------------------------------------------------------------------

def fetch_order_items(order_id):
    rows = get_db().execute(
        """
        SELECT oi.quantity, oi.customisation, oi.price, mi.name, mi.category
        FROM order_items AS oi
        JOIN menu_items AS mi ON mi.id = oi.menu_item_id
        WHERE oi.order_id = ?
        ORDER BY oi.id
        """,
        (order_id,),
    ).fetchall()
    return [
        {
            "name": row["name"],
            "category": row["category"],
            "quantity": row["quantity"],
            "customisation": row["customisation"],
            "price": row["price"],
            "line_total": round(float(row["price"]) * row["quantity"], 2),
        }
        for row in rows
    ]


def load_order(order_id):
    order = get_db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        return None, []
    return order, fetch_order_items(order_id)


def validate_checkout(form):
    customer_name = form.get("customer_name", "").strip()
    order_type = form.get("order_type", "").strip()
    address = form.get("address", "").strip()
    errors = []

    if len(customer_name) < 2:
        errors.append("Please enter your name (at least 2 characters).")
    elif len(customer_name) > 60:
        errors.append("Your name must be 60 characters or fewer.")

    if order_type not in ("pickup", "delivery"):
        errors.append("Please choose Pickup or Delivery.")

    if order_type == "delivery":
        if len(address) < 5:
            errors.append("Please enter a delivery address (at least 5 characters).")
        elif len(address) > 200:
            errors.append("The delivery address must be 200 characters or fewer.")
    else:
        address = ""

    return {
        "customer_name": customer_name,
        "order_type": order_type,
        "address": address,
    }, errors


def create_order(clean_data, cart_lines, order_type):
    """Insert the order and items in one transaction, linked to the user if any."""
    db = get_db()
    totals = calculate_totals(cart_lines, order_type)
    address = clean_data["address"] if order_type == "delivery" else None
    user_id = session.get("user_id")

    try:
        cursor = db.execute(
            """
            INSERT INTO orders
                (customer_name, order_type, address, user_id, subtotal,
                 delivery_fee, tax, discount, promo_code, total,
                 kitchen_note, cutlery, payment_status, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Paid', 'Received')
            """,
            (
                clean_data["customer_name"], order_type, address, user_id,
                totals["subtotal"], totals["delivery_fee"], totals["tax"],
                totals["discount"], totals["promo_code"], totals["total"],
                get_kitchen_note(), 1 if wants_cutlery() else 0,
            ),
        )
        order_id = cursor.lastrowid
        for line in cart_lines:
            db.execute(
                """
                INSERT INTO order_items
                    (order_id, menu_item_id, quantity, customisation, price)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    order_id, line["menu_item_id"], line["quantity"],
                    line["customisation"], line["unit_price"],
                ),
            )
        db.commit()
        return order_id
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Could not create order")
        return None


# ---------------------------------------------------------------------------
# Admin image upload helper
# ---------------------------------------------------------------------------

def save_uploaded_image(file):
    """Validate and store an admin image. Returns a path relative to static/."""
    if file is None or not file.filename:
        return None

    filename = secure_filename(file.filename)
    if "." not in filename:
        raise ValueError("The image must have a .png, .jpg, .jpeg or .webp extension.")
    extension = filename.rsplit(".", 1)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Only PNG, JPG, JPEG and WEBP images are allowed.")

    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{extension}"
    file.save(UPLOAD_FOLDER / stored_name)
    return f"img/{stored_name}"


# ---------------------------------------------------------------------------
# Template context
# ---------------------------------------------------------------------------

@app.context_processor
def inject_layout_values():
    user = get_current_user()
    endpoint = request.endpoint or ""
    is_staff_endpoint = endpoint.startswith("staff") or endpoint.startswith("admin")
    staff_area = is_staff_endpoint and (
        user is None or user["role"] in ("staff", "admin")
    )
    if endpoint == "order_detail" and user and user["role"] in ("staff", "admin"):
        staff_area = True
    return {
        "cart_count": get_cart_quantity(),
        "currency": CURRENCY,
        "current_order_type": current_order_type(),
        "free_delivery_threshold": FREE_DELIVERY_THRESHOLD,
        "delivery_fee": DELIVERY_FEE,
        "menu_categories": [
            {"id": category.lower(), "name": category, "icon": CATEGORY_META[category]["icon"]}
            for category in CATEGORY_ORDER
        ],
        "current_username": user["username"] if user else None,
        "current_role": user["role"] if user else None,
        "is_authenticated": user is not None,
        "csrf_token": get_csrf_token(),
        "staff_area": staff_area,
        "workspace_label": (
            "Admin workspace" if user and user["role"] == "admin" else "Staff workspace"
        ),
    }


# ---------------------------------------------------------------------------
# Customer account routes
# ---------------------------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    """Create a customer account, hash the password and log the user in."""
    if get_current_user() is not None:
        user = get_current_user()
        return redirect(url_for("staff_dashboard") if user["role"] in ("staff", "admin") else url_for("my_orders"))

    form_data = {"username": "", "email": ""}
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        form_data = {"username": username, "email": email}
        errors = []

        if not username or not email or not password or not confirm_password:
            errors.append("All fields are required.")
        if not USERNAME_RE.match(username):
            errors.append("Username must be 3–30 characters using letters, numbers, ., _ or -.")
        if not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if not errors:
            try:
                db = get_db()
                if db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
                    errors.append("That username is already taken.")
                if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
                    errors.append("That email is already registered.")
            except sqlite3.Error:
                app.logger.exception("Registration lookup failed")
                flash("We could not check that account. Please try again.", "error")
                return render_template("register.html", form_data=form_data)

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("register.html", form_data=form_data)

        try:
            db = get_db()
            cursor = db.execute(
                """
                INSERT INTO users (username, email, password_hash, role)
                VALUES (?, ?, ?, 'customer')
                """,
                (username, email, generate_password_hash(password)),
            )
            db.commit()
            user = db.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
            login_account(user)
            flash(f"Welcome to Campus Crunch, {username}!", "success")
            return redirect(url_for("my_orders"))
        except sqlite3.IntegrityError:
            db.rollback()
            flash("That username or email is already registered.", "error")
        except sqlite3.Error:
            db.rollback()
            app.logger.exception("Registration insert failed")
            flash("We could not create your account. Please try again.", "error")

    return render_template("register.html", form_data=form_data)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log in a customer, staff member or admin using username or email."""
    if get_current_user() is not None:
        current = get_current_user()
        return redirect(url_for("staff_dashboard") if current["role"] in ("staff", "admin") else url_for("my_orders"))

    next_url = safe_next_url(request.values.get("next"))
    username_prefill = ""
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        username_prefill = identifier

        if not identifier or not password:
            flash("Please enter your username/email and password.", "error")
        else:
            try:
                user = get_db().execute(
                    "SELECT * FROM users WHERE username = ? OR email = ?",
                    (identifier, identifier.lower()),
                ).fetchone()
            except sqlite3.Error:
                app.logger.exception("Login lookup failed")
                flash("We could not log you in right now. Please try again.", "error")
                return render_template("login.html", username_prefill=username_prefill, next_url=next_url)

            if user is not None and check_password_hash(user["password_hash"], password):
                login_account(user)
                flash(f"Welcome back, {user['username']}!", "success")
                if next_url:
                    return redirect(next_url)
                if user["role"] in ("staff", "admin"):
                    return redirect(url_for("staff_dashboard"))
                return redirect(url_for("my_orders"))
            flash("Incorrect username/email or password.", "error")

    return render_template("login.html", username_prefill=username_prefill, next_url=next_url)


@app.post("/logout")
def logout():
    """Log out any customer, staff member or admin."""
    user = get_current_user()
    role = user["role"] if user else None
    logout_account()
    flash("You have been logged out.", "success")
    return redirect(url_for("staff_login") if role in ("staff", "admin") else url_for("menu"))


# ---------------------------------------------------------------------------
# Customer menu, cart and checkout
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    return redirect(url_for("menu"))


@app.get("/menu")
def menu():
    return render_template("menu.html")


@app.get("/cart")
def cart():
    return redirect(url_for("menu", cart="open"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart_lines = get_cart_lines()
    if not cart_lines:
        flash("Your cart is empty. Add something delicious first.", "error")
        return redirect(url_for("menu"))

    order_type = current_order_type()
    user = get_current_user()
    form_data = {
        "customer_name": user["username"] if user else "",
        "order_type": order_type,
        "address": "",
    }
    checkout_errors = []
    payment_failed = False

    if request.method == "POST":
        clean_data, checkout_errors = validate_checkout(request.form)
        form_data = clean_data
        payment_action = request.form.get("payment_action", "pay")
        if payment_action not in ("pay", "fail"):
            checkout_errors.append("Please choose a payment option.")

        submitted_type = clean_data["order_type"]
        if submitted_type in ("pickup", "delivery"):
            order_type = submitted_type
            session["order_type"] = submitted_type

        if checkout_errors:
            totals = calculate_totals(cart_lines, order_type)
            return render_template(
                "checkout.html", cart_lines=cart_lines, totals=totals,
                form_data=form_data, checkout_errors=checkout_errors,
                payment_failed=False, promo=current_promo(),
                kitchen_note=get_kitchen_note(), cutlery=wants_cutlery(),
            )

        if payment_action == "fail":
            totals = calculate_totals(cart_lines, order_type)
            flash(
                "Payment failed (simulated). No order was created and you were "
                "not charged. Try again or cancel.",
                "error",
            )
            return render_template(
                "checkout.html", cart_lines=cart_lines, totals=totals,
                form_data=form_data, checkout_errors=[], payment_failed=True,
                promo=current_promo(), kitchen_note=get_kitchen_note(),
                cutlery=wants_cutlery(),
            )

        order_id = create_order(clean_data, cart_lines, order_type)
        if order_id is None:
            totals = calculate_totals(cart_lines, order_type)
            flash("Sorry, we could not save your order. Please try again.", "error")
            return render_template(
                "checkout.html", cart_lines=cart_lines, totals=totals,
                form_data=form_data, checkout_errors=[], payment_failed=False,
                promo=current_promo(), kitchen_note=get_kitchen_note(),
                cutlery=wants_cutlery(),
            )

        session.pop("cart", None)
        session.pop("promo_code", None)
        session.pop("kitchen_note", None)
        session["cutlery"] = True
        session["last_order_id"] = order_id
        flash(f"Payment successful. Order #{order_id} is in the kitchen!", "success")
        return redirect(url_for("confirmation", order_id=order_id))

    totals = calculate_totals(cart_lines, order_type)
    return render_template(
        "checkout.html", cart_lines=cart_lines, totals=totals,
        form_data=form_data, checkout_errors=[], payment_failed=False,
        promo=current_promo(), kitchen_note=get_kitchen_note(),
        cutlery=wants_cutlery(),
    )


@app.get("/confirmation/<int:order_id>")
def confirmation(order_id):
    if session.get("last_order_id") != order_id:
        flash("That receipt is no longer available. Use Track Order instead.", "error")
        return redirect(url_for("track_order"))

    order, items = load_order(order_id)
    if order is None:
        flash("Order not found.", "error")
        return redirect(url_for("menu"))

    status_index = STATUS_STEPS.index(order["status"]) if order["status"] in STATUS_STEPS else -1
    return render_template(
        "confirmation.html", order=order, items=items,
        status_steps=STATUS_STEPS, status_index=status_index,
    )


@app.get("/track")
def track_order():
    order_number = request.args.get("order_number", "").strip()
    error = None
    order = None
    items = []
    status_index = -1
    can_cancel = False

    if order_number:
        normalised = order_number[1:] if order_number.startswith("#") else order_number
        if not normalised.isdigit() or int(normalised) <= 0:
            error = "Please enter a valid order number, for example 12."
        else:
            order, items = load_order(int(normalised))
            if order is None:
                error = f"We could not find an order with number {normalised}."
            else:
                order_number = normalised
                status_index = (
                    STATUS_STEPS.index(order["status"])
                    if order["status"] in STATUS_STEPS else -1
                )
                user = get_current_user()
                can_cancel = bool(
                    user and order["user_id"] == user["id"]
                    and order["status"] == "Received"
                )

    return render_template(
        "track.html", order=order, items=items, error=error,
        order_number=order_number, status_steps=STATUS_STEPS,
        status_index=status_index, can_cancel=can_cancel,
    )


# ---------------------------------------------------------------------------
# Customer order history, receipt, cancel and reorder
# ---------------------------------------------------------------------------

@app.get("/my-orders")
@login_required
def my_orders():
    user = get_current_user()
    try:
        orders = get_db().execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC, id DESC",
            (user["id"],),
        ).fetchall()
    except sqlite3.Error:
        app.logger.exception("Could not load order history")
        flash("We could not load your orders right now.", "error")
        orders = []

    order_rows = [{"order": order, "items": fetch_order_items(order["id"])} for order in orders]
    return render_template("my_orders.html", order_rows=order_rows)


@app.get("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    user = get_current_user()
    order, items = load_order(order_id)
    if order is None:
        abort(404)
    if user["role"] not in ("staff", "admin") and order["user_id"] != user["id"]:
        abort(403)

    can_cancel = order["user_id"] == user["id"] and order["status"] == "Received"
    return render_template(
        "order_detail.html", order=order, items=items, can_cancel=can_cancel,
    )


@app.post("/orders/<int:order_id>/cancel")
@login_required
def cancel_my_order(order_id):
    """Customers may cancel only their own order while it is Received."""
    user = get_current_user()
    order = get_db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        abort(404)
    if order["user_id"] != user["id"]:
        abort(403)

    next_url = safe_next_url(request.form.get("next")) or url_for("my_orders")
    if order["status"] != "Received":
        flash(
            f"Order #{order_id} is already {order['status']} and can no longer be cancelled.",
            "error",
        )
        return redirect(next_url)

    try:
        cursor = get_db().execute(
            """
            UPDATE orders
            SET status = 'Cancelled', payment_status = 'Refunded'
            WHERE id = ? AND user_id = ? AND status = 'Received'
            """,
            (order_id, user["id"]),
        )
        get_db().commit()
        if cursor.rowcount == 1:
            flash(f"Order #{order_id} was cancelled and your payment is marked refunded.", "success")
        else:
            flash("That order changed before it could be cancelled.", "error")
    except sqlite3.Error:
        get_db().rollback()
        app.logger.exception("Customer cancellation failed")
        flash("We could not cancel that order. Please try again.", "error")

    return redirect(next_url)


@app.post("/api/orders/<int:order_id>/reorder")
def api_reorder(order_id):
    """Add all still-available items from one of the user's past orders."""
    user = get_current_user()
    if user is None:
        return jsonify({"error": "Please log in to reorder."}), 401

    order = get_db().execute(
        "SELECT id FROM orders WHERE id = ? AND user_id = ?",
        (order_id, user["id"]),
    ).fetchone()
    if order is None:
        return jsonify({"error": "That order was not found in your history."}), 404

    rows = get_db().execute(
        """
        SELECT oi.quantity, oi.customisation, mi.*
        FROM order_items AS oi
        JOIN menu_items AS mi ON mi.id = oi.menu_item_id
        WHERE oi.order_id = ?
        ORDER BY oi.id
        """,
        (order_id,),
    ).fetchall()

    added_count = 0
    skipped = []
    try:
        for row in rows:
            if not row["available"]:
                skipped.append(row["name"])
                continue
            size, extras = parse_customisation(row["customisation"], row["category"])
            try:
                add_cart_entry(row, row["quantity"], size, extras)
                added_count += 1
            except ValueError:
                skipped.append(f"{row['name']} (cart limit reached)")
    except sqlite3.Error:
        app.logger.exception("Reorder failed")
        return jsonify({"error": "We could not reorder those items."}), 500

    if added_count and skipped:
        message = f"Order #{order_id} added. Some unavailable items were skipped."
    elif added_count:
        message = f"Order #{order_id} added back to your cart."
    else:
        message = "None of those items are currently available."

    payload = cart_payload(message)
    payload["skipped"] = skipped
    payload["added_count"] = added_count
    return jsonify(payload)


# ---------------------------------------------------------------------------
# Menu and cart JSON endpoints
# ---------------------------------------------------------------------------

@app.get("/api/menu")
def api_menu():
    rows = get_db().execute(
        "SELECT * FROM menu_items WHERE available = 1 ORDER BY id"
    ).fetchall()

    sections = []
    for category in CATEGORY_ORDER:
        items = (
            [row for row in rows if row["is_popular"]]
            if category == "Popular"
            else [row for row in rows if row["category"] == category]
        )
        if items:
            sections.append({
                "id": category.lower(),
                "name": category,
                "subtitle": CATEGORY_META[category]["subtitle"],
                "icon": CATEGORY_META[category]["icon"],
                "items": [serialize_item(row) for row in items],
            })

    return jsonify({
        "currency": CURRENCY,
        "sections": sections,
        "categories": [
            {"id": category.lower(), "name": category, "icon": CATEGORY_META[category]["icon"]}
            for category in CATEGORY_ORDER
        ],
        "free_delivery_threshold": FREE_DELIVERY_THRESHOLD,
        "delivery_fee": DELIVERY_FEE,
    })


@app.get("/api/cart")
def api_cart():
    return jsonify(cart_payload())


def parse_json():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@app.post("/api/cart/add")
def api_add_to_cart():
    data = parse_json()
    try:
        item_id = int(data.get("item_id"))
        quantity = int(data.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid cart item or quantity."}), 400

    size = data.get("size", "Medium")
    extras = data.get("extras", [])
    if not 1 <= quantity <= MAX_ITEM_QUANTITY:
        return jsonify({"error": f"Quantity must be between 1 and {MAX_ITEM_QUANTITY}."}), 400
    if size not in SIZE_OPTIONS:
        return jsonify({"error": "Please choose a valid size."}), 400
    if not isinstance(extras, list) or any(not isinstance(extra, str) for extra in extras):
        return jsonify({"error": "Invalid extras selection."}), 400

    item = get_db().execute(
        "SELECT * FROM menu_items WHERE id = ? AND available = 1", (item_id,)
    ).fetchone()
    if item is None:
        return jsonify({"error": "That item is not available."}), 404

    allowed = {name for name, _price in EXTRAS.get(item["category"], [])}
    if any(extra not in allowed for extra in extras):
        return jsonify({"error": "One of those extras is not available."}), 400

    try:
        add_cart_entry(item, quantity, size, extras)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    payload = cart_payload(f"{item['name']} added to your cart.")
    payload["added_item_id"] = item_id
    return jsonify(payload)


@app.patch("/api/cart/update")
def api_update_cart():
    data = parse_json()
    line_id = data.get("line_id")
    try:
        quantity = int(data.get("quantity"))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid quantity."}), 400
    if not 1 <= quantity <= MAX_ITEM_QUANTITY:
        return jsonify({"error": f"Quantity must be between 1 and {MAX_ITEM_QUANTITY}."}), 400

    cart = get_cart()
    for entry in cart:
        if isinstance(entry, dict) and entry.get("line_id") == line_id:
            entry["quantity"] = quantity
            save_cart(cart)
            return jsonify(cart_payload("Cart updated."))
    return jsonify({"error": "That cart line no longer exists."}), 404


@app.post("/api/cart/remove")
def api_remove_cart_line():
    data = parse_json()
    line_id = data.get("line_id")
    cart = get_cart()
    for index, entry in enumerate(cart):
        if isinstance(entry, dict) and entry.get("line_id") == line_id:
            cart.pop(index)
            save_cart(cart)
            return jsonify(cart_payload("Item removed from your order."))
    return jsonify({"error": "That cart line no longer exists."}), 404


@app.post("/api/cart/preferences")
def api_cart_preferences():
    data = parse_json()
    if "order_type" in data:
        if data["order_type"] not in ("pickup", "delivery"):
            return jsonify({"error": "Invalid order type."}), 400
        session["order_type"] = data["order_type"]
    if "kitchen_note" in data:
        note = data["kitchen_note"]
        if not isinstance(note, str):
            return jsonify({"error": "Invalid kitchen note."}), 400
        note = note.strip()
        if len(note) > MAX_NOTE_LENGTH:
            return jsonify({"error": f"Kitchen note must be {MAX_NOTE_LENGTH} characters or fewer."}), 400
        session["kitchen_note"] = note
    if "cutlery" in data:
        session["cutlery"] = bool(data["cutlery"])
    return jsonify(cart_payload())


@app.post("/api/cart/promo")
def api_apply_promo():
    data = parse_json()
    code = str(data.get("code", "")).strip().upper()
    if code not in PROMO_CODES:
        return jsonify({"error": "That promo code is not valid."}), 400
    session["promo_code"] = code
    return jsonify(cart_payload(f"Promo {code} applied — {PROMO_CODES[code]}% off."))


@app.delete("/api/cart/promo")
def api_remove_promo():
    session.pop("promo_code", None)
    return jsonify(cart_payload("Promo code removed."))


@app.get("/api/orders/<int:order_id>/status")
def api_order_status(order_id):
    order = get_db().execute("SELECT id, status FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        return jsonify({"error": "Order not found."}), 404
    index = STATUS_STEPS.index(order["status"]) if order["status"] in STATUS_STEPS else -1
    return jsonify({
        "id": order["id"], "status": order["status"],
        "status_index": index, "steps": list(STATUS_STEPS),
    })


# ---------------------------------------------------------------------------
# Staff routes
# ---------------------------------------------------------------------------

@app.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    """Staff/admin login (customers use /login)."""
    user = get_current_user()
    if user and user["role"] in ("staff", "admin"):
        return redirect(url_for("staff_dashboard"))
    if user:
        flash("You are logged in as a customer. Log out first to use the staff login.", "error")
        return redirect(url_for("menu"))

    username_prefill = ""
    next_url = safe_next_url(request.values.get("next"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        username_prefill = username
        if not username or not password:
            flash("Please enter both your username and password.", "error")
        else:
            try:
                account = get_db().execute(
                    "SELECT * FROM users WHERE username = ? OR email = ?",
                    (username, username.lower()),
                ).fetchone()
            except sqlite3.Error:
                app.logger.exception("Staff login lookup failed")
                flash("We could not log you in right now.", "error")
                return render_template("staff_login.html", username_prefill=username_prefill, next_url=next_url)

            if account is None or account["role"] not in ("staff", "admin"):
                flash("This account does not have staff access.", "error")
            elif check_password_hash(account["password_hash"], password):
                login_account(account)
                flash(f"Welcome back, {account['username']}!", "success")
                return redirect(next_url or url_for("staff_dashboard"))
            else:
                flash("Incorrect username or password.", "error")

    return render_template("staff_login.html", username_prefill=username_prefill, next_url=next_url)


@app.post("/staff/logout")
def staff_logout():
    logout_account()
    flash("You have been logged out.", "success")
    return redirect(url_for("staff_login"))


@app.get("/staff")
@role_required("staff")
def staff_dashboard():
    """Kitchen board with Active / Completed / Cancelled filters."""
    requested_filter = request.args.get("filter", "active")
    if requested_filter not in ("active", "completed", "cancelled"):
        requested_filter = "active"

    try:
        db = get_db()
        counts_rows = db.execute(
            "SELECT status, COUNT(*) AS amount FROM orders GROUP BY status"
        ).fetchall()
        counts = {row["status"]: row["amount"] for row in counts_rows}
        filter_counts = {
            "active": sum(counts.get(status, 0) for status in ACTIVE_STATUSES),
            "completed": counts.get("Completed", 0),
            "cancelled": counts.get("Cancelled", 0),
        }
        status_counts = {
            "Received": counts.get("Received", 0),
            "Preparing": counts.get("Preparing", 0),
            "Ready": counts.get("Ready", 0),
        }

        if requested_filter == "completed":
            orders = db.execute(
                "SELECT * FROM orders WHERE status = 'Completed' ORDER BY created_at DESC, id DESC"
            ).fetchall()
        elif requested_filter == "cancelled":
            orders = db.execute(
                "SELECT * FROM orders WHERE status = 'Cancelled' ORDER BY created_at DESC, id DESC"
            ).fetchall()
        else:
            orders = db.execute(
                "SELECT * FROM orders WHERE status IN ('Received', 'Preparing', 'Ready') "
                "ORDER BY created_at DESC, id DESC"
            ).fetchall()
    except sqlite3.Error:
        app.logger.exception("Staff dashboard query failed")
        flash("We could not load the order board right now.", "error")
        orders = []
        filter_counts = {"active": 0, "completed": 0, "cancelled": 0}
        status_counts = {"Received": 0, "Preparing": 0, "Ready": 0}

    order_rows = [{"order": order, "items": fetch_order_items(order["id"])} for order in orders]
    return render_template(
        "staff_dashboard.html",
        order_rows=order_rows,
        active_count=filter_counts["active"],
        filter_counts=filter_counts,
        status_counts=status_counts,
        current_filter=requested_filter,
        next_status=NEXT_STATUS,
    )


@app.post("/staff/orders/<int:order_id>/advance")
@role_required("staff")
def advance_order(order_id):
    db = get_db()
    try:
        order = db.execute("SELECT id, status FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order is None:
            flash("Order not found.", "error")
            return redirect(url_for("staff_dashboard"))
        next_status = NEXT_STATUS.get(order["status"])
        if next_status is None:
            flash("Only active orders can be advanced.", "error")
            return redirect(url_for("staff_dashboard"))

        cursor = db.execute(
            "UPDATE orders SET status = ? WHERE id = ? AND status = ?",
            (next_status, order_id, order["status"]),
        )
        db.commit()
        if cursor.rowcount == 1:
            flash(f"Order #{order_id} is now {next_status}.", "success")
        else:
            flash("That order changed. Refresh and try again.", "error")
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Advancing order failed")
        flash("We could not update that order. Please try again.", "error")
    return redirect(url_for("staff_dashboard"))


@app.post("/staff/orders/<int:order_id>/cancel")
@role_required("staff")
def cancel_order(order_id):
    db = get_db()
    try:
        order = db.execute("SELECT id, status FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order is None:
            flash("Order not found.", "error")
        elif order["status"] in ("Completed", "Cancelled"):
            flash("Completed or cancelled orders cannot be cancelled again.", "error")
        else:
            cursor = db.execute(
                """
                UPDATE orders
                SET status = 'Cancelled', payment_status = 'Refunded'
                WHERE id = ? AND status NOT IN ('Completed', 'Cancelled')
                """,
                (order_id,),
            )
            db.commit()
            if cursor.rowcount == 1:
                flash(f"Order #{order_id} has been cancelled and marked refunded.", "success")
            else:
                flash("That order changed. Refresh and try again.", "error")
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Staff cancellation failed")
        flash("We could not cancel that order. Please try again.", "error")
    return redirect(url_for("staff_dashboard"))


# ---------------------------------------------------------------------------
# Admin menu management
# ---------------------------------------------------------------------------

@app.get("/admin")
@role_required("admin")
def admin_index():
    return redirect(url_for("admin_dashboard"))


@app.get("/admin/dashboard")
@role_required("admin")
def admin_dashboard():
    """Sales overview with count-up cards and best-selling bars."""
    try:
        db = get_db()
        today_orders = db.execute(
            "SELECT COUNT(*) FROM orders "
            "WHERE date(created_at, 'localtime') = date('now', 'localtime')"
        ).fetchone()[0]
        today_revenue = db.execute(
            "SELECT COALESCE(SUM(total), 0) FROM orders "
            "WHERE date(created_at, 'localtime') = date('now', 'localtime') "
            "AND status != 'Cancelled'"
        ).fetchone()[0]
        total_orders = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        active_orders = db.execute(
            "SELECT COUNT(*) FROM orders WHERE status IN ('Received', 'Preparing', 'Ready')"
        ).fetchone()[0]

        top_items = db.execute(
            """
            SELECT mi.name, SUM(oi.quantity) AS quantity
            FROM order_items AS oi
            JOIN orders AS o ON o.id = oi.order_id
            JOIN menu_items AS mi ON mi.id = oi.menu_item_id
            WHERE o.status != 'Cancelled'
            GROUP BY mi.id, mi.name
            ORDER BY quantity DESC, mi.name
            LIMIT 5
            """
        ).fetchall()
        max_quantity = max((row["quantity"] for row in top_items), default=0)

        status_rows = db.execute(
            "SELECT status, COUNT(*) AS amount FROM orders GROUP BY status"
        ).fetchall()
        status_counts = {row["status"]: row["amount"] for row in status_rows}
        status_counts = {
            status: status_counts.get(status, 0)
            for status in ("Received", "Preparing", "Ready", "Completed", "Cancelled")
        }

        recent_orders = db.execute(
            "SELECT * FROM orders ORDER BY created_at DESC, id DESC LIMIT 10"
        ).fetchall()
    except sqlite3.Error:
        app.logger.exception("Admin dashboard query failed")
        flash("We could not load the sales dashboard.", "error")
        today_orders = today_revenue = total_orders = active_orders = 0
        top_items, max_quantity, status_counts, recent_orders = [], 0, {}, []

    return render_template(
        "admin_dashboard.html",
        today_orders=today_orders,
        today_revenue=today_revenue,
        total_orders=total_orders,
        active_orders=active_orders,
        top_items=top_items,
        max_quantity=max_quantity,
        status_counts=status_counts,
        recent_orders=recent_orders,
    )


@app.get("/admin/menu")
@role_required("admin")
def admin_menu():
    try:
        items = get_db().execute(
            "SELECT * FROM menu_items ORDER BY category, name"
        ).fetchall()
    except sqlite3.Error:
        app.logger.exception("Admin menu query failed")
        flash("We could not load the menu.", "error")
        items = []
    return render_template("admin_menu.html", items=items)


def admin_menu_form(item=None):
    """Shared GET/POST logic for adding and editing menu items."""
    form_data = {
        "name": item["name"] if item else "",
        "category": item["category"] if item else "Burgers",
        "description": item["description"] if item else "",
        "price": item["price"] if item else "",
        "available": bool(item["available"]) if item else True,
    }

    if request.method == "POST":
        form_data = {
            "name": request.form.get("name", "").strip(),
            "category": request.form.get("category", "").strip(),
            "description": request.form.get("description", "").strip(),
            "price": request.form.get("price", "").strip(),
            "available": request.form.get("available") == "on",
        }
        errors = []
        if not form_data["name"]:
            errors.append("Name is required.")
        elif len(form_data["name"]) > 100:
            errors.append("Name must be 100 characters or fewer.")
        if form_data["category"] not in ADMIN_CATEGORIES:
            errors.append("Please choose a valid category.")
        if len(form_data["description"]) > 500:
            errors.append("Description must be 500 characters or fewer.")

        price = None
        try:
            price = float(form_data["price"])
            if not math.isfinite(price) or price <= 0:
                raise ValueError
        except (TypeError, ValueError):
            errors.append("Price must be a positive number.")

        new_image = None
        upload = request.files.get("image")

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "admin_menu_form.html", item=item, form_data=form_data,
                categories=ADMIN_CATEGORIES,
            )

        if upload and upload.filename:
            try:
                new_image = save_uploaded_image(upload)
            except (ValueError, OSError):
                app.logger.exception("Image upload failed")
                flash(
                    "Image upload failed. Use a .png, .jpg, .jpeg or .webp file under 4 MB.",
                    "error",
                )
                return render_template(
                    "admin_menu_form.html", item=item, form_data=form_data,
                    categories=ADMIN_CATEGORIES,
                )

        image_path = new_image if new_image else (item["image"] if item else "")
        emoji = CATEGORY_META[form_data["category"]]["icon"]
        old_price = item["old_price"] if item else None
        badge = item["badge"] if item else None
        # The original "deal" old price must remain above the current price.
        # Clear it (and a Deal badge) when the admin raises the price.
        if old_price is not None and price >= old_price:
            old_price = None
            if badge == "Deal":
                badge = None
        try:
            db = get_db()
            if item is None:
                db.execute(
                    """
                    INSERT INTO menu_items
                        (name, category, description, price, old_price, image,
                         emoji, badge, is_popular, available)
                    VALUES (?, ?, ?, ?, NULL, ?, ?, NULL, 0, ?)
                    """,
                    (
                        form_data["name"], form_data["category"], form_data["description"],
                        price, image_path, emoji, 1 if form_data["available"] else 0,
                    ),
                )
                message = f"{form_data['name']} was added to the menu."
            else:
                db.execute(
                    """
                    UPDATE menu_items
                    SET name = ?, category = ?, description = ?, price = ?,
                        old_price = ?, image = ?, emoji = ?, badge = ?, available = ?
                    WHERE id = ?
                    """,
                    (
                        form_data["name"], form_data["category"], form_data["description"],
                        price, old_price, image_path, emoji, badge,
                        1 if form_data["available"] else 0, item["id"],
                    ),
                )
                message = f"{form_data['name']} was updated."
            db.commit()
            flash(message, "success")
            return redirect(url_for("admin_menu"))
        except sqlite3.Error:
            get_db().rollback()
            app.logger.exception("Saving menu item failed")
            flash("We could not save that menu item. Please try again.", "error")

    return render_template(
        "admin_menu_form.html", item=item, form_data=form_data,
        categories=ADMIN_CATEGORIES,
    )


@app.route("/admin/menu/add", methods=["GET", "POST"])
@role_required("admin")
def admin_menu_add():
    return admin_menu_form()


@app.route("/admin/menu/<int:item_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def admin_menu_edit(item_id):
    item = get_db().execute("SELECT * FROM menu_items WHERE id = ?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    return admin_menu_form(item)


@app.post("/admin/menu/<int:item_id>/delete")
@role_required("admin")
def admin_menu_delete(item_id):
    db = get_db()
    try:
        item = db.execute("SELECT * FROM menu_items WHERE id = ?", (item_id,)).fetchone()
        if item is None:
            flash("That menu item no longer exists.", "error")
            return redirect(url_for("admin_menu"))

        usage = db.execute(
            "SELECT COUNT(*) FROM order_items WHERE menu_item_id = ?", (item_id,)
        ).fetchone()[0]
        if usage:
            db.execute("UPDATE menu_items SET available = 0 WHERE id = ?", (item_id,))
            db.commit()
            flash(
                f"{item['name']} appears in {usage} past order line(s), so it was "
                "marked unavailable instead of deleted.",
                "error",
            )
        else:
            db.execute("DELETE FROM menu_items WHERE id = ?", (item_id,))
            db.commit()
            flash(f"{item['name']} was deleted.", "success")
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Deleting menu item failed")
        flash("We could not delete that menu item. Please try again.", "error")
    return redirect(url_for("admin_menu"))


@app.post("/admin/menu/<int:item_id>/toggle")
@role_required("admin")
def admin_menu_toggle(item_id):
    """Quick availability toggle used by fetch/AJAX."""
    data = parse_json()
    try:
        item = get_db().execute(
            "SELECT id, available FROM menu_items WHERE id = ?", (item_id,)
        ).fetchone()
        if item is None:
            return jsonify({"error": "That menu item no longer exists."}), 404

        requested = data.get("available")
        new_value = int(bool(requested)) if isinstance(requested, bool) else (0 if item["available"] else 1)
        get_db().execute(
            "UPDATE menu_items SET available = ? WHERE id = ?", (new_value, item_id)
        )
        get_db().commit()
        return jsonify({
            "id": item_id,
            "available": bool(new_value),
            "message": "Item is now available." if new_value else "Item is now unavailable.",
        })
    except sqlite3.Error:
        get_db().rollback()
        app.logger.exception("Availability toggle failed")
        return jsonify({"error": "We could not update availability."}), 500


# ---------------------------------------------------------------------------
# Error pages
# ---------------------------------------------------------------------------

@app.errorhandler(400)
def bad_request(_error):
    return render_template(
        "403.html", code=400, error_title="Request could not be accepted",
        error_message="Your session may have expired. Refresh the page and try again.",
    ), 400


@app.errorhandler(403)
def forbidden(_error):
    return render_template(
        "403.html", code=403, error_title="Access denied",
        error_message="Your account does not have permission to open that page.",
    ), 403


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


@app.errorhandler(413)
def upload_too_large(_error):
    return render_template(
        "403.html", code=413, error_title="File too large",
        error_message="Images must be smaller than 4 MB.",
    ), 413


@app.errorhandler(sqlite3.Error)
def database_error(_error):
    """Last-resort friendly page for an unexpected database failure."""
    app.logger.exception("Unhandled database error")
    return render_template(
        "403.html", code=500, error_title="Something went wrong",
        error_message="We could not complete that request. Please try again.",
    ), 500


# ---------------------------------------------------------------------------
# Development entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
