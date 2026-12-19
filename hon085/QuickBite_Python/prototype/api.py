"""The JSON addresses used by the mobile app.

The mobile app has no logic of its own. It sends JSON here, and these functions
call the same orders.py and pricing.py that the web pages use. That is why a
phone order and a web order follow the same rules and reach the same kitchen board.

There is no login for customers: an order can only be read, paid or cancelled by
someone who knows both its number and the phone number it was placed with.
"""
from flask import Blueprint, current_app, jsonify, request

import orders
from order_status import LABELS
from payment import METHODS
from pricing import DELIVERY_FEE, DELIVERY_MINIMUM, MAX_QUANTITY, OrderError, load_item, quote

api = Blueprint("api", __name__, url_prefix="/api")


@api.errorhandler(OrderError)
def show_error(error):
    """Every problem is answered the same way: {"error": "what went wrong"}."""
    return jsonify(error=error.message), error.status


def read_json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise OrderError("Send the request as a JSON object.")
    return data


def text(data, name):
    """One text value from the request, or "" when it is missing."""
    value = data.get(name)
    return value if isinstance(value, str) else ""


def is_id(value):
    return type(value) is int and 0 < value < 10**9


def read_cart(data):
    """Check the shape of the cart. The prices and options are checked in pricing.py."""
    cart = data.get("cart")
    if not isinstance(cart, list):
        raise OrderError("The cart must be a list.")
    lines = []
    for line in cart:
        options = line.get("option_ids", []) if isinstance(line, dict) else None
        if not isinstance(options, list) or not all(is_id(n) for n in options) \
                or not is_id(line.get("item_id")) or type(line.get("quantity")) is not int:
            raise OrderError("A cart line needs item_id, quantity and option_ids as whole numbers.")
        lines.append({"item_id": line["item_id"], "quantity": line["quantity"], "option_ids": options})
    return lines


def order_json(order):
    """What the mobile app needs to show one order."""
    names = ("order_no", "status", "status_label", "fulfilment", "address", "note", "subtotal", "delivery_fee",
             "discount", "total", "payment_status", "payment_method", "payment_ref", "minutes", "can_cancel")
    data = {name: order[name] for name in names}
    data["lines"] = [{n: line[n] for n in ("name", "options", "quantity", "line_total")} for line in order["lines"]]
    data["steps"] = [{"status": s, "label": LABELS[s]} for s in order["steps"]]
    data["history"] = [{"label": LABELS[h["status"]], "time": h["changed_at"][11:16]} for h in order["history"]]
    return data


@api.get("/menu")
def menu():
    db = current_app.db
    categories = []
    for cat in db.execute("SELECT * FROM categories ORDER BY sort").fetchall():
        ids = db.execute("SELECT id FROM menu_items WHERE category_id = ? ORDER BY id", (cat["id"],)).fetchall()
        categories.append({"name": cat["name"], "items": [load_item(db, row["id"]) for row in ids]})
    return jsonify(categories=categories, payment_methods=METHODS, delivery_fee=DELIVERY_FEE,
                   delivery_minimum=DELIVERY_MINIMUM, max_quantity=MAX_QUANTITY)


@api.post("/quote")
def price_quote():
    """The bill for a cart, worked out by the server. Nothing is saved."""
    data = read_json()
    return jsonify(quote(current_app.db, read_cart(data), data.get("fulfilment"), text(data, "promo_code")))


@api.post("/orders")
def place_order():
    data = read_json()
    details = {n: text(data, n) for n in ("name", "phone", "address", "note", "promo_code")}
    order_no = orders.place_order(current_app.db, read_cart(data), data.get("fulfilment"), **details)
    return jsonify(order_json(orders.track_order(current_app.db, order_no, details["phone"]))), 201


@api.get("/orders/<order_no>")
def track_order(order_no):
    """The phone number is sent in a header, so it does not end up in web addresses or logs."""
    phone = request.headers.get("X-Customer-Phone", "")
    return jsonify(order_json(orders.track_order(current_app.db, order_no, phone)))


@api.post("/orders/<order_no>/pay")
def pay_order(order_no):
    data = read_json()
    result = orders.pay_order(current_app.db, order_no, text(data, "phone"), text(data, "method"),
                              text(data, "card_number"), text(data, "expiry"), text(data, "cvv"),
                              confirmed=data.get("confirmed") is True)
    return jsonify(result)


@api.post("/orders/<order_no>/cancel")
def cancel_order(order_no):
    phone = text(read_json(), "phone")
    orders.cancel_by_customer(current_app.db, order_no, phone)
    return jsonify(order_json(orders.track_order(current_app.db, order_no, phone)))
