import hmac
import json
import os
import threading
from datetime import datetime

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "orders.json")
IMAGE_DIR = os.path.join(BASE_DIR, "static", "images")

app = Flask(__name__)

# Secret key signs the login cookie. Set SECRET_KEY on a real server.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# The admin password. Set ADMIN_PASSWORD before you share the app!
DEFAULT_PASSWORD = "change-this-password"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", DEFAULT_PASSWORD)

lock = threading.Lock()

# The menu. "slug" is the name of the photo file in static/images
MENU = [
    {"id": 1, "slug": "baghrir", "name": "Baghrir with Honey", "desc": "Thousand-hole semolina pancakes with butter and warm honey.", "price": 7.5, "category": "breakfast", "emoji": "🥞"},
    {"id": 2, "slug": "msemen", "name": "Msemen and Butter", "desc": "Flaky layered flatbread, pan-fried and served with honey.", "price": 6.5, "category": "breakfast", "emoji": "🫓"},
    {"id": 3, "slug": "bissara", "name": "Bissara Fava Soup", "desc": "Creamy fava bean soup with olive oil, cumin and paprika.", "price": 7, "category": "breakfast", "emoji": "🥣"},
    {"id": 4, "slug": "harira", "name": "Harira Soup", "desc": "Tomato, lentil and chickpea soup with lemon and dates.", "price": 7.5, "category": "lunch", "emoji": "🍲"},
    {"id": 5, "slug": "pastilla", "name": "Chicken Pastilla", "desc": "Crisp pastry pie with spiced chicken and almonds.", "price": 12, "category": "lunch", "emoji": "🥧"},
    {"id": 6, "slug": "couscous", "name": "Vegetable Couscous", "desc": "Steamed couscous with carrots, zucchini and chickpeas.", "price": 13, "category": "lunch", "emoji": "🍚"},
    {"id": 7, "slug": "kefta-tagine", "name": "Kefta Tagine with Eggs", "desc": "Spiced meatballs in tomato sauce with eggs cooked on top.", "price": 13.5, "category": "dinner", "emoji": "🍳"},
    {"id": 8, "slug": "chicken-tagine", "name": "Chicken Tagine", "desc": "Slow-cooked chicken with preserved lemon, olives and saffron.", "price": 15, "category": "dinner", "emoji": "🍗"},
    {"id": 9, "slug": "lamb-tagine", "name": "Lamb Tagine with Prunes", "desc": "Tender lamb simmered with prunes, almonds and sesame.", "price": 16.5, "category": "dinner", "emoji": "🍖"},
]

BY_ID = {item["id"]: item for item in MENU}


def find_image(slug):
    """Return the photo path if a photo exists in static/images, else None."""
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        if os.path.exists(os.path.join(IMAGE_DIR, slug + ext)):
            return "images/" + slug + ext
    return None


def load_orders():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return []


def save_orders(orders):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(orders, file, ensure_ascii=False, indent=2)


def is_admin():
    return session.get("admin") is True


# ---------- Customer pages ----------

@app.route("/")
def home():
    menu = [dict(item, photo=find_image(item["slug"])) for item in MENU]
    return render_template("index.html", menu=menu, hero_photo=find_image("chicken-tagine"))


@app.route("/order", methods=["POST"])
def place_order():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()[:80]
    phone = str(data.get("phone", "")).strip()[:30]
    address = str(data.get("address", "")).strip()[:200]
    cart = data.get("cart", {})
    if not isinstance(cart, dict):
        cart = {}

    items = []
    total = 0
    for item_id, qty in cart.items():
        try:
            item = BY_ID[int(item_id)]
            qty = int(qty)
        except (KeyError, ValueError, TypeError):
            continue
        if qty < 1 or qty > 20:
            continue
        cost = item["price"] * qty
        total += cost
        items.append({"name": item["name"], "qty": qty, "cost": round(cost, 2)})

    if not (name and phone and address and items):
        return jsonify({"ok": False, "message": "Please add a dish and fill in your name, phone and address."}), 400

    with lock:
        orders = load_orders()
        number = len(orders) + 1
        orders.append({
            "number": number,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "name": name,
            "phone": phone,
            "address": address,
            "items": items,
            "total": round(total, 2),
            "status": "new",
        })
        save_orders(orders)

    return jsonify({"ok": True, "number": number, "total": round(total, 2)})


# ---------- Admin pages ----------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        password = request.form.get("password", "")
        if hmac.compare_digest(password.encode("utf-8"), ADMIN_PASSWORD.encode("utf-8")):
            session["admin"] = True
            return redirect(url_for("admin"))
        error = "Wrong password. Try again."
    return render_template("login.html", error=error)


@app.route("/admin")
def admin():
    if not is_admin():
        return redirect(url_for("admin_login"))
    orders = list(reversed(load_orders()))
    revenue = sum(order["total"] for order in orders)
    new_count = sum(1 for order in orders if order["status"] == "new")
    return render_template("admin.html", orders=orders, revenue=revenue, new_count=new_count)


@app.route("/admin/done/<int:number>", methods=["POST"])
def admin_done(number):
    if not is_admin():
        return redirect(url_for("admin_login"))
    with lock:
        orders = load_orders()
        for order in orders:
            if order["number"] == number:
                order["status"] = "done"
        save_orders(orders)
    return redirect(url_for("admin"))


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    if ADMIN_PASSWORD == DEFAULT_PASSWORD:
        print("WARNING: you are using the default admin password.")
        print("Set ADMIN_PASSWORD before you share the app with other people.")
    # Debug mode (auto reload) only when you ask for it: set FLASK_DEBUG=1
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
