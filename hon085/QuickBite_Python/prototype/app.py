"""QuickBite web app (Flask).

Each function below is one web page or one button. They read the form,
call the logic in orders.py / pricing.py, and show an HTML template from
the templates/ folder. The mobile app uses the same logic through api.py.

Run it with:  python app.py   then open http://localhost:5000
"""
import os
import secrets
import sys
import threading
from datetime import timedelta
from functools import wraps

import segno
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

import database
import orders
from api import api
from order_status import LABELS
from payment import METHODS, WALLETS
from pricing import DELIVERY_FEE, DELIVERY_MINIMUM, MAX_QUANTITY, OrderError, load_item, price_line, yuan


def one_at_a_time(wsgi_app):
    """Answer one request at a time, so two requests never use the database together."""
    lock = threading.Lock()

    def handle(environ, start_response):
        with lock:
            return wsgi_app(environ, start_response)
    return handle


def create_app(db_path=database.DB_FILE):
    app = Flask(__name__)
    # The secret key signs the session cookie so it cannot be changed by the user.
    app.secret_key = os.environ.get("QUICKBITE_SECRET") or secrets.token_hex(16)
    # The cookie cannot be read by page scripts (HttpOnly, Flask's default), is not sent
    # from other websites (SameSite=Strict), and a staff login lasts at most 8 hours.
    app.config.update(SESSION_COOKIE_SAMESITE="Strict", PERMANENT_SESSION_LIFETIME=timedelta(hours=8))
    db = database.setup(db_path)
    app.db = db  # kept on the app so the API and the tests can use the same database
    app.wsgi_app = one_at_a_time(app.wsgi_app)
    app.register_blueprint(api)  # the JSON addresses used by the mobile app (api.py)

    # Make these available inside every template.
    app.jinja_env.globals.update(yuan=yuan, LABELS=LABELS, METHODS=METHODS)

    @app.context_processor
    def cart_count():
        return {"cart_count": sum(line["quantity"] for line in session.get("cart", [])),
                "staff": session.get("staff")}

    # ---------- helpers ----------

    def staff_required(manager_only=False):
        """Put @staff_required() above a staff page to make it need a login."""
        def decorator(page):
            @wraps(page)
            def wrapper(*args, **kwargs):
                user = session.get("staff")
                if user is None:
                    flash("Please sign in first.")
                    return redirect(url_for("staff_login"))
                if manager_only and user["role"] != "MANAGER":
                    abort(403)
                return page(*args, **kwargs)
            return wrapper
        return decorator

    def my_phone(order_no):
        """The phone number this browser used for an order, if any."""
        return session.get("my_orders", {}).get(order_no)

    def remember_order(order_no, phone):
        my_orders = session.get("my_orders", {})
        my_orders[order_no] = phone
        session["my_orders"] = my_orders

    # ---------- customer pages ----------

    @app.get("/")
    def menu():
        categories = []
        for cat in db.execute("SELECT * FROM categories ORDER BY sort"):
            items = db.execute("SELECT * FROM menu_items WHERE category_id = ? ORDER BY id", (cat["id"],)).fetchall()
            categories.append({"name": cat["name"], "items": items})
        return render_template("menu.html", categories=categories)

    @app.route("/item/<int:item_id>", methods=["GET", "POST"])
    def item_page(item_id):
        item = load_item(db, item_id)
        if item is None:
            abort(404)
        if request.method == "POST":
            # Each option group is one form field holding the ids that were ticked.
            option_ids = []
            for group in item["groups"]:
                option_ids += [int(v) for v in request.form.getlist(f"group-{group['id']}")]
            line = {"item_id": item_id, "quantity": request.form.get("quantity", type=int),
                    "option_ids": option_ids}
            try:
                price_line(db, line)  # check the choices before they go in the cart
            except OrderError as error:
                flash(error.message, "warn")
                return render_template("item.html", item=item, chosen=option_ids,
                                       quantity=line["quantity"] or 1, max_quantity=MAX_QUANTITY), error.status
            session["cart"] = session.get("cart", []) + [line]
            flash(f"Added {item['name']} to your cart.")
            return redirect(url_for("menu"))
        return render_template("item.html", item=item, chosen=[], quantity=1, max_quantity=MAX_QUANTITY)

    @app.get("/cart")
    def cart():
        lines, problems = [], []
        for index, line in enumerate(session.get("cart", [])):
            try:
                priced = price_line(db, line)
                priced["index"] = index
                lines.append(priced)
            except OrderError as error:  # e.g. the item sold out after it was added
                problems.append((index, error.message))
        subtotal = sum(line["line_total"] for line in lines)
        return render_template("cart.html", lines=lines, problems=problems, subtotal=subtotal,
                               form=session.get("checkout_form", {}),
                               delivery_fee=DELIVERY_FEE, delivery_minimum=DELIVERY_MINIMUM)

    @app.post("/cart/remove/<int:index>")
    def remove_from_cart(index):
        cart_lines = session.get("cart", [])
        if 0 <= index < len(cart_lines):
            cart_lines.pop(index)
            session["cart"] = cart_lines
        return redirect(url_for("cart"))

    @app.post("/cart/quantity/<int:index>")
    def change_quantity(index):
        cart_lines = session.get("cart", [])
        quantity = request.form.get("quantity", type=int)
        if 0 <= index < len(cart_lines):
            if quantity is None or not 1 <= quantity <= MAX_QUANTITY:
                flash(f"Quantity must be between 1 and {MAX_QUANTITY}.", "warn")
            else:
                cart_lines[index]["quantity"] = quantity
                session["cart"] = cart_lines
        return redirect(url_for("cart"))

    @app.post("/checkout")
    def checkout():
        form = request.form.to_dict()
        session["checkout_form"] = form  # keep what was typed if something is wrong
        try:
            order_no = orders.place_order(db, session.get("cart", []), form.get("fulfilment"),
                                          form.get("name"), form.get("phone"), form.get("address"),
                                          form.get("note"), form.get("promo_code"))
        except OrderError as error:
            flash(error.message, "warn")
            return redirect(url_for("cart"))
        remember_order(order_no, orders.clean_phone(form.get("phone")))
        session["cart"] = []
        session.pop("checkout_form", None)
        return redirect(url_for("pay", order_no=order_no))

    def unpaid_order(order_no):
        """The order if this browser may pay for it now, or None if there is nothing left to pay."""
        try:
            order = orders.track_order(db, order_no, my_phone(order_no) or "none")
        except OrderError:
            abort(404)
        return order if order["status"] == "PENDING_PAYMENT" else None

    def try_payment(order_no, method, **details):
        """Send one payment attempt and go to the page that fits the result."""
        try:
            result = orders.pay_order(db, order_no, my_phone(order_no), method, **details)
        except OrderError as error:
            flash(error.message, "warn")
            return redirect(url_for("track", order_no=order_no))
        if result["approved"] and result["paid"]:
            flash(f"Payment approved: {result['label']} (reference {result['reference']}). "
                  "The kitchen has your order.")
        elif result["approved"]:
            flash("The kitchen has your order. Please pay in cash when you receive it.")
        elif result["attempts_left"] <= 0:
            flash("Payment failed three times, so the order was cancelled.", "warn")
        else:
            left = result["attempts_left"]
            flash(f"{result['reason']} You have {left} more {'try' if left == 1 else 'tries'}.", "warn")
            return redirect(url_for("pay", order_no=order_no))
        return redirect(url_for("track", order_no=order_no))

    @app.route("/pay/<order_no>", methods=["GET", "POST"])
    def pay(order_no):
        order = unpaid_order(order_no)
        if order is None:
            return redirect(url_for("track", order_no=order_no))
        if request.method == "POST":
            f = request.form
            if f.get("method") in WALLETS:  # WeChat Pay and Alipay continue on a QR code page
                return redirect(url_for("pay_wallet", order_no=order_no, method=f["method"]))
            return try_payment(order_no, f.get("method"), card_number=f.get("card_number"),
                               expiry=f.get("expiry"), cvv=f.get("cvv"))
        return render_template("pay.html", order=order)

    @app.route("/pay/<order_no>/wallet/<method>", methods=["GET", "POST"])
    def pay_wallet(order_no, method):
        """The QR code page for WeChat Pay and Alipay, with a pretend phone next to it."""
        if method not in WALLETS:
            abort(404)
        order = unpaid_order(order_no)
        if order is None:
            return redirect(url_for("track", order_no=order_no))
        if request.method == "POST":
            return try_payment(order_no, method, confirmed=request.form.get("answer") == "confirm")
        text = f"QuickBite demo payment (simulated): {METHODS[method]}, order {order_no}, {yuan(order['total'])}"
        qr_code = segno.make(text, error="m").svg_inline(scale=6, border=2)
        return render_template("pay_wallet.html", order=order, method=method, qr_code=qr_code)

    @app.route("/track", methods=["GET", "POST"])
    def track_lookup():
        if request.method == "POST":
            order_no = request.form.get("order_no", "").strip().upper()
            phone = request.form.get("phone", "")
            try:
                orders.find_order(db, order_no, phone)
            except OrderError as error:
                flash(error.message, "warn")
                return render_template("track_lookup.html"), 404
            remember_order(order_no, orders.clean_phone(phone))
            return redirect(url_for("track", order_no=order_no))
        return render_template("track_lookup.html")

    @app.get("/track/<order_no>")
    def track(order_no):
        phone = my_phone(order_no)
        if phone is None:
            return redirect(url_for("track_lookup"))
        try:
            order = orders.track_order(db, order_no, phone)
        except OrderError:
            return redirect(url_for("track_lookup"))
        return render_template("track.html", order=order)

    @app.post("/track/<order_no>/cancel")
    def cancel(order_no):
        try:
            orders.cancel_by_customer(db, order_no, my_phone(order_no) or "none")
            flash("Your order was cancelled. Anything you paid has been refunded.")
        except OrderError as error:
            flash(error.message, "warn")
        return redirect(url_for("track", order_no=order_no))

    # ---------- staff pages ----------

    @app.route("/staff/login", methods=["GET", "POST"])
    def staff_login():
        if request.method == "POST":
            user = db.execute("SELECT * FROM staff_users WHERE username = ?",
                              (request.form.get("username", "").strip(),)).fetchone()
            if user is None or not check_password_hash(user["password_hash"], request.form.get("password", "")):
                flash("Wrong username or password.", "warn")
                return render_template("staff_login.html"), 401
            session.permanent = True  # use the 8-hour lifetime set above
            session["staff"] = {"username": user["username"], "name": user["name"], "role": user["role"]}
            return redirect(url_for("staff_board"))
        return render_template("staff_login.html")

    @app.post("/staff/logout")
    def staff_logout():
        session.pop("staff", None)
        flash("You have signed out.")
        return redirect(url_for("staff_login"))

    @app.get("/staff")
    @staff_required()
    def staff_board():
        board = {status: [] for status in ("RECEIVED", "PREPARING", "READY", "OUT_FOR_DELIVERY")}
        for order in orders.active_orders(db):
            board[order["status"]].append(order)
        return render_template("staff_board.html", board=board)

    @app.post("/staff/orders/<order_no>/status")
    @staff_required()
    def staff_update_status(order_no):
        try:
            orders.update_status(db, order_no, request.form.get("status"), session["staff"]["name"])
        except OrderError as error:
            flash(error.message, "warn")
        return redirect(url_for("staff_board"))

    @app.get("/staff/orders")
    @staff_required()
    def staff_all_orders():
        rows = db.execute("SELECT * FROM orders WHERE status != 'PENDING_PAYMENT'"
                          " ORDER BY created_at DESC, id DESC LIMIT 100").fetchall()
        return render_template("staff_orders.html", orders=[orders.order_details(db, r) for r in rows])

    @app.get("/staff/menu")
    @staff_required(manager_only=True)
    def staff_menu():
        items = db.execute("SELECT m.*, c.name AS category FROM menu_items m JOIN categories c"
                           " ON c.id = m.category_id ORDER BY c.sort, m.id").fetchall()
        return render_template("staff_menu.html", items=items)

    @app.post("/staff/menu/<int:item_id>/toggle")
    @staff_required(manager_only=True)
    def staff_toggle_item(item_id):
        with db:
            db.execute("UPDATE menu_items SET is_available = 1 - is_available WHERE id = ?", (item_id,))
        return redirect(url_for("staff_menu"))

    @app.get("/staff/sales")
    @staff_required(manager_only=True)
    def staff_sales():
        return render_template("staff_sales.html", summary=orders.sales_summary(db))

    return app


if __name__ == "__main__":
    # Normally only this computer can open the app. "python app.py --lan" also lets a
    # phone on the same Wi-Fi connect, which is needed to try the mobile app on a real phone.
    host = "0.0.0.0" if "--lan" in sys.argv else "127.0.0.1"
    create_app().run(host=host, port=5000, debug=False, threaded=True)
