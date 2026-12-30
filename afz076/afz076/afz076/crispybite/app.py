"""Zippy - fast food ordering system (Flask). Run: python app.py"""
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, close_db, init_db

app = Flask(__name__)
app.secret_key = "change-me-for-real-use"
app.teardown_appcontext(close_db)
app.jinja_env.filters["money"] = lambda v: f"¥{v:.2f}"

FLOW = ["Received", "Preparing", "Ready", "Completed"]
DELIVERY_FLOW = ["Received", "Preparing", "Ready", "Out for Delivery", "Completed"]
DELIVERY_FEE = 8.0

def flow(o):
    return DELIVERY_FLOW if o["order_type"] == "Delivery" else FLOW

def login_required(role=None):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if "uid" not in session:
                return redirect(url_for("login", next=request.path))
            if role and session["role"] not in (role, "admin"):
                abort(403)
            return f(*a, **k)
        return w
    return deco

# ---------- menu and cart (FR2-FR5) ----------
@app.route("/")
def menu():
    m = {}
    for i in db().execute("SELECT * FROM menu_items WHERE available=1 ORDER BY id"):
        m.setdefault(i["category"], []).append(i)
    return render_template("menu.html", menu=m)

@app.route("/item/<int:iid>", methods=["GET", "POST"])
def item(iid):
    it = db().execute("SELECT * FROM menu_items WHERE id=? AND available=1", (iid,)).fetchone() or abort(404)
    opts = db().execute("SELECT * FROM item_options WHERE item_id=?", (iid,)).fetchall()
    if request.method == "POST":
        valid = lambda k: {o["name"] for o in opts if o["kind"] == k}
        price = {o["name"]: o["price"] for o in opts}
        size = request.form.get("size", "")
        size = size if size in valid("size") else ""
        extras = [e for e in request.form.getlist("extra") if e in valid("extra")]
        removals = [r for r in request.form.getlist("remove") if r in valid("remove")]
        qty = max(1, min(10, int(request.form.get("qty", 1) or 1)))
        parts = ([size] if size else []) + (["+ " + ", ".join(extras)] if extras else []) + (removals or [])
        line = {"name": it["name"], "details": " | ".join(parts), "qty": qty,
                "unit": it["price"] + price.get(size, 0) + sum(price[e] for e in extras)}
        c = session.get("cart", [])
        c.append(line)
        session["cart"] = c
        flash(f"{it['name']} added to cart.")
        return redirect(url_for("menu"))
    return render_template("item.html", item=it, opts=opts)

@app.route("/cart")
def cart():
    c = session.get("cart", [])
    return render_template("cart.html", cart=c, sub=sum(x["unit"] * x["qty"] for x in c))

@app.route("/cart/update/<int:i>", methods=["POST"])
def cart_update(i):
    c = session.get("cart", [])
    if 0 <= i < len(c):
        c[i]["qty"] += int(request.form["delta"])
        if c[i]["qty"] < 1:
            c.pop(i)
        session["cart"] = c
    return redirect(url_for("cart"))

# ---------- checkout and payment (FR6-FR8) ----------
@app.route("/checkout", methods=["GET", "POST"])
@login_required()
def checkout():
    c = session.get("cart", [])
    if not c:
        return redirect(url_for("cart"))
    sub = sum(x["unit"] * x["qty"] for x in c)
    if request.method == "POST":
        f = request.form
        otype, addr = f.get("order_type", "Pickup"), f.get("address", "").strip()
        promo, method = f.get("promo", "").strip().upper(), f.get("method", "Card")
        pr = db().execute("SELECT percent FROM promo_codes WHERE code=?", (promo,)).fetchone() if promo else None
        err = None
        if otype == "Delivery" and len(addr) < 5:
            err = "Enter a delivery address."
        elif promo and not pr:
            err = "Promo code not recognised."
        elif method == "Card":
            card = f.get("card", "").replace(" ", "")
            if not (card.isdigit() and len(card) == 16):
                err = "Enter a 16-digit card number."
            elif card.endswith("0002"):  # simulated gateway: this card is always declined
                err = "Payment declined. Try another card."
        if err:
            flash(err)
        else:
            disc = round(sub * pr["percent"] / 100, 2) if pr else 0
            fee = DELIVERY_FEE if otype == "Delivery" else 0
            oid = db().execute(
                "INSERT INTO orders(user_id,order_type,address,payment_method,subtotal,discount,delivery_fee,total,promo) VALUES(?,?,?,?,?,?,?,?,?)",
                (session["uid"], otype, addr, method, sub, disc, fee, sub - disc + fee, promo if pr else None)).lastrowid
            for x in c:
                db().execute("INSERT INTO order_items(order_id,name,details,qty,line_total) VALUES(?,?,?,?,?)",
                             (oid, x["name"], x["details"], x["qty"], x["unit"] * x["qty"]))
            db().commit()
            session["cart"] = []
            return redirect(url_for("order", oid=oid))
    return render_template("checkout.html", sub=sub, fee=DELIVERY_FEE)

# ---------- order tracking (FR11, FR12, FR15) ----------
def get_order(oid):
    o = db().execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone() or abort(404)
    if o["user_id"] != session["uid"] and session["role"] not in ("staff", "admin"):
        abort(403)
    return o

@app.route("/order/<int:oid>")
@login_required()
def order(oid):
    o = get_order(oid)
    items = db().execute("SELECT * FROM order_items WHERE order_id=?", (oid,)).fetchall()
    steps = flow(o)
    return render_template("order.html", o=o, items=items, steps=steps,
                           idx=steps.index(o["status"]) if o["status"] in steps else -1)

@app.route("/order/<int:oid>/cancel", methods=["POST"])
@login_required()
def cancel(oid):
    o = get_order(oid)
    if o["user_id"] == session["uid"] and o["status"] == "Received":
        db().execute("UPDATE orders SET status='Cancelled' WHERE id=?", (oid,))
        db().commit()
        flash("Order cancelled. Your payment will be refunded.")
    return redirect(url_for("order", oid=oid))

@app.route("/orders")
@login_required()
def orders():
    rows = db().execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (session["uid"],)).fetchall()
    return render_template("orders.html", orders=rows)

# ---------- staff dashboard (FR9, FR10) ----------
@app.route("/staff")
@login_required("staff")
def staff():
    cols = {s: [] for s in DELIVERY_FLOW[:-1]}
    for r in db().execute("SELECT * FROM orders WHERE status NOT IN ('Completed','Cancelled') ORDER BY id"):
        o = dict(r)
        o["items"] = db().execute("SELECT * FROM order_items WHERE order_id=?", (o["id"],)).fetchall()
        s = flow(o)
        o["nxt"] = s[s.index(o["status"]) + 1]
        cols[o["status"]].append(o)
    return render_template("staff.html", cols=cols)

@app.route("/staff/advance/<int:oid>", methods=["POST"])
@login_required("staff")
def advance(oid):
    o = db().execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone() or abort(404)
    s = flow(o)
    if o["status"] in s and o["status"] != "Completed":
        db().execute("UPDATE orders SET status=? WHERE id=?", (s[s.index(o["status"]) + 1], oid))
        db().commit()
    return redirect(url_for("staff"))

# ---------- admin: menu management (FR13) ----------
@app.route("/admin/menu")
@login_required("admin")
def admin_menu():
    items = db().execute("SELECT * FROM menu_items ORDER BY category, id").fetchall()
    stats = db().execute("SELECT COUNT(*) n, COALESCE(SUM(total),0) rev FROM orders WHERE status!='Cancelled'").fetchone()
    return render_template("admin_menu.html", items=items, stats=stats)

@app.route("/admin/item", methods=["GET", "POST"])
@app.route("/admin/item/<int:iid>", methods=["GET", "POST"])
@login_required("admin")
def admin_item(iid=None):
    it = db().execute("SELECT * FROM menu_items WHERE id=?", (iid,)).fetchone() if iid else None
    if iid and not it:
        abort(404)
    if request.method == "POST":
        f = request.form
        name, cat = f.get("name", "").strip(), f.get("category", "").strip()
        try:
            price = float(f.get("price", ""))
        except ValueError:
            price = -1
        if not name or not cat or price <= 0:
            flash("Enter a name, a category and a price above 0.")
        else:
            vals = (cat, name, f.get("description", "").strip(), price, f.get("image", "").strip() or "none.jpg", 1 if f.get("available") else 0)
            if it:
                db().execute("UPDATE menu_items SET category=?,name=?,description=?,price=?,image=?,available=? WHERE id=?", vals + (iid,))
            else:
                db().execute("INSERT INTO menu_items(category,name,description,price,image,available) VALUES(?,?,?,?,?,?)", vals)
            db().commit()
            flash("Menu item saved.")
            return redirect(url_for("admin_menu"))
    return render_template("admin_item.html", it=it)

@app.route("/admin/item/<int:iid>/toggle", methods=["POST"])
@login_required("admin")
def admin_toggle(iid):
    db().execute("UPDATE menu_items SET available = 1 - available WHERE id=?", (iid,))
    db().commit()
    return redirect(url_for("admin_menu"))

# ---------- accounts (FR1) ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        n, e, p = (request.form.get(k, "").strip() for k in ("name", "email", "password"))
        if not n or "@" not in e or len(p) < 6:
            flash("Enter your name, a valid email and a password of at least 6 characters.")
        elif db().execute("SELECT 1 FROM users WHERE email=?", (e,)).fetchone():
            flash("That email is already registered.")
        else:
            uid = db().execute("INSERT INTO users(name,email,password) VALUES(?,?,?)", (n, e, generate_password_hash(p))).lastrowid
            db().commit()
            session.update(uid=uid, name=n, role="customer")
            return redirect(url_for("menu"))
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db().execute("SELECT * FROM users WHERE email=?", (request.form.get("email", "").strip(),)).fetchone()
        if u and check_password_hash(u["password"], request.form.get("password", "")):
            session.update(uid=u["id"], name=u["name"], role=u["role"])
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") else url_for("staff" if u["role"] != "customer" else "menu"))
        flash("Wrong email or password.")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("menu"))

with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)
