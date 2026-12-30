import sqlite3
from functools import wraps
from flask import Flask, render_template, session, redirect, url_for, request
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "pials-food-world-secret-v2"  # needed to keep the login and cart in the session

DATABASE = "fastfood.db"
ORDER_STATUSES = ["Received", "Preparing", "Ready", "Completed"]
SIZE_EXTRA = {"Regular": 0.0, "Large": 1.0}  # extra price for each meal size
CATEGORIES = ["Burgers", "Chicken", "Sides", "Drinks", "Desserts"]


def get_db():
    """Open the database. Use it with 'with' so changes are saved automatically."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # lets us use column names like item["name"]
    return conn


def init_db():
    """Create the tables, then add starter food and the staff and admin accounts."""
    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'customer');
            CREATE TABLE IF NOT EXISTS menu_items (id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL, category TEXT NOT NULL, price REAL NOT NULL, emoji TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL, customer_name TEXT NOT NULL, phone TEXT NOT NULL,
                order_type TEXT NOT NULL, address TEXT, payment_method TEXT NOT NULL,
                total REAL NOT NULL, status TEXT NOT NULL DEFAULT 'Received',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS order_items (id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL, item_name TEXT NOT NULL, size TEXT NOT NULL,
                note TEXT, price REAL NOT NULL, qty INTEGER NOT NULL);
        """)
        if not db.execute("SELECT 1 FROM menu_items").fetchone():
            db.executemany(
                "INSERT INTO menu_items (name, category, price, emoji) VALUES (?, ?, ?, ?)",
                [("Classic Burger", "Burgers", 5.99, "🍔"), ("Cheese Burger", "Burgers", 6.99, "🧀"),
                 ("Fried Chicken", "Chicken", 7.49, "🍗"), ("Chicken Wings", "Chicken", 6.49, "🍖"),
                 ("French Fries", "Sides", 2.99, "🍟"), ("Chicken Nuggets", "Sides", 3.99, "🥡"),
                 ("Cola", "Drinks", 1.99, "🥤"), ("Orange Juice", "Drinks", 2.49, "🍊")])
        if not db.execute("SELECT 1 FROM users").fetchone():
            db.executemany(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                [("admin", generate_password_hash("admin123"), "admin"),
                 ("staff", generate_password_hash("staff123"), "staff")])


def login_required(*roles):
    """Allow a page only for logged-in users, and only for the given roles (if any)."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if roles and session["role"] not in roles:
                return redirect(url_for("menu"))
            return view(*args, **kwargs)
        return wrapper
    return decorator


@app.context_processor
def inject_globals():
    """Make cart count, username and role available in every HTML page."""
    return {"cart_count": sum(line["qty"] for line in session.get("cart", [])),
            "username": session.get("username"), "role": session.get("role")}


def get_cart_items():
    """Return the cart lines (with prices) and the total. Each cart line is item id, size, note, qty."""
    items, total = [], 0
    with get_db() as db:
        for index, line in enumerate(session.get("cart", [])):
            food = db.execute("SELECT * FROM menu_items WHERE id = ?", (line["item_id"],)).fetchone()
            if food:
                price = food["price"] + SIZE_EXTRA[line["size"]]
                items.append({"index": index, "name": food["name"], "emoji": food["emoji"],
                              "size": line["size"], "note": line["note"], "price": price,
                              "qty": line["qty"], "subtotal": price * line["qty"]})
                total += price * line["qty"]
    return items, total


@app.route("/register", methods=["GET", "POST"])
def register():
    """Create a new customer account."""
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db() as db:
            taken = db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
            if len(username) < 3:
                error = "Username must be at least 3 characters."
            elif len(password) < 4:
                error = "Password must be at least 4 characters."
            elif password != request.form.get("confirm"):
                error = "Passwords do not match."
            elif taken:
                error = "This username is already taken."
            else:
                cursor = db.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'customer')",
                    (username, generate_password_hash(password)))
                session.update(user_id=cursor.lastrowid, username=username, role="customer")
                return redirect(url_for("menu"))
    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log in as customer, staff or admin."""
    error = None
    if request.method == "POST":
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE username = ?",
                              (request.form.get("username", "").strip(),)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.update(user_id=user["id"], username=user["username"], role=user["role"])
            # admin and staff go to their own page, customers go to the menu
            return redirect(url_for({"admin": "admin", "staff": "staff"}.get(user["role"], "menu")))
        error = "Wrong username or password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    """Log out and clear the session."""
    session.clear()
    return redirect(url_for("menu"))


@app.route("/change-password", methods=["GET", "POST"])
@login_required()
def change_password():
    """Let any logged-in user change their own password."""
    error = success = None
    if request.method == "POST":
        new = request.form.get("new_password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
            if not check_password_hash(user["password_hash"], request.form.get("current_password", "")):
                error = "Current password is wrong."
            elif len(new) < 4:
                error = "New password must be at least 4 characters."
            elif new != request.form.get("confirm_password"):
                error = "New passwords do not match."
            else:
                db.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                           (generate_password_hash(new), session["user_id"]))
                success = "Password changed successfully."
    return render_template("change_password.html", error=error, success=success)


@app.route("/")
def menu():
    """Show all menu items on the home page."""
    with get_db() as db:
        items = db.execute("SELECT * FROM menu_items ORDER BY category, name").fetchall()
    return render_template("menu.html", items=items)


@app.route("/add/<int:item_id>", methods=["POST"])
def add_to_cart(item_id):
    """Add one item (with the chosen size and note) to the cart."""
    size = request.form.get("size", "Regular")
    note = request.form.get("note", "").strip()
    if size not in SIZE_EXTRA:
        size = "Regular"
    cart = session.get("cart", [])
    for line in cart:
        if (line["item_id"], line["size"], line["note"]) == (item_id, size, note):
            line["qty"] += 1  # same item, size and note: just increase the quantity
            break
    else:
        cart.append({"item_id": item_id, "size": size, "note": note, "qty": 1})
    session["cart"] = cart
    return redirect(url_for("menu"))


@app.route("/cart")
def view_cart():
    """Show the cart page."""
    items, total = get_cart_items()
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/<action>/<int:index>", methods=["POST"])
def change_cart(action, index):
    """Increase, decrease or remove one cart line."""
    cart = session.get("cart", [])
    if 0 <= index < len(cart):
        if action == "increase":
            cart[index]["qty"] += 1
        elif action == "decrease":
            cart[index]["qty"] -= 1
        elif action == "remove":
            cart[index]["qty"] = 0
        cart = [line for line in cart if line["qty"] > 0]  # drop empty lines
    session["cart"] = cart
    return redirect(url_for("view_cart"))


@app.route("/checkout", methods=["GET", "POST"])
@login_required("customer")
def checkout():
    """Show the checkout form and place the order."""
    items, total = get_cart_items()
    if not items:
        return redirect(url_for("view_cart"))  # nothing to order
    error = None
    if request.method == "POST":
        form = request.form
        name, phone = form.get("name", "").strip(), form.get("phone", "").strip()
        order_type, address = form.get("order_type", "Pickup"), form.get("address", "").strip()
        if not name or not phone:
            error = "Please enter your name and phone number."
        elif order_type == "Delivery" and not address:
            error = "Please enter a delivery address."
        else:
            with get_db() as db:  # save the order, then its items
                order_id = db.execute(
                    """INSERT INTO orders (user_id, customer_name, phone, order_type, address, payment_method, total)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (session["user_id"], name, phone, order_type, address,
                     form.get("payment", "Cash"), total)).lastrowid
                db.executemany(
                    "INSERT INTO order_items (order_id, item_name, size, note, price, qty) VALUES (?, ?, ?, ?, ?, ?)",
                    [(order_id, i["name"], i["size"], i["note"], i["price"], i["qty"]) for i in items])
            session["cart"] = []  # empty the cart after ordering
            return redirect(url_for("order_status", order_id=order_id))
    return render_template("checkout.html", items=items, total=total, error=error)


@app.route("/my-orders")
@login_required("customer")
def my_orders():
    """Show all orders of the logged-in customer."""
    with get_db() as db:
        orders = db.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
                            (session["user_id"],)).fetchall()
    return render_template("my_orders.html", orders=orders)


@app.route("/order/<int:order_id>")
@login_required()
def order_status(order_id):
    """Show the order details and its current status."""
    with get_db() as db:
        order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        order_items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    # a customer can only see their own orders
    if order is None or (session["role"] == "customer" and order["user_id"] != session["user_id"]):
        return redirect(url_for("menu"))
    return render_template("order.html", order=order, order_items=order_items,
                           statuses=ORDER_STATUSES, current_step=ORDER_STATUSES.index(order["status"]))


@app.route("/staff")
@login_required("staff", "admin")
def staff():
    """Show all orders, newest first, with their items."""
    with get_db() as db:
        orders = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        entries = [{"order": order,
                    "items": db.execute("SELECT * FROM order_items WHERE order_id = ?", (order["id"],)).fetchall()}
                   for order in orders]
    return render_template("staff.html", orders=entries, statuses=ORDER_STATUSES)


@app.route("/staff/update/<int:order_id>", methods=["POST"])
@login_required("staff", "admin")
def update_status(order_id):
    """Move an order to the next status (Received, Preparing, Ready, Completed)."""
    with get_db() as db:
        order = db.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order and order["status"] != ORDER_STATUSES[-1]:  # not already completed
            next_status = ORDER_STATUSES[ORDER_STATUSES.index(order["status"]) + 1]
            db.execute("UPDATE orders SET status = ? WHERE id = ?", (next_status, order_id))
    return redirect(url_for("staff"))


@app.route("/admin", methods=["GET", "POST"])
@login_required("admin")
def admin():
    """List the menu and add a new food item."""
    error = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "")
        emoji = request.form.get("emoji", "").strip() or "🍽️"
        try:
            price = float(request.form.get("price", ""))
        except ValueError:
            price = 0
        if not name:
            error = "Please enter the food name."
        elif category not in CATEGORIES:
            error = "Please choose a category."
        elif not price > 0:
            error = "Price must be a positive number."
        else:
            with get_db() as db:
                db.execute("INSERT INTO menu_items (name, category, price, emoji) VALUES (?, ?, ?, ?)",
                           (name, category, price, emoji))
            return redirect(url_for("admin"))
    with get_db() as db:
        items = db.execute("SELECT * FROM menu_items ORDER BY category, name").fetchall()
    return render_template("admin.html", items=items, categories=CATEGORIES, error=error)


@app.route("/admin/delete/<int:item_id>", methods=["POST"])
@login_required("admin")
def delete_item(item_id):
    """Remove a food item from the menu."""
    with get_db() as db:
        db.execute("DELETE FROM menu_items WHERE id = ?", (item_id,))
    return redirect(url_for("admin"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)