"""Order logic: placing, paying, tracking, cancelling and moving orders
through the kitchen. The web pages in app.py only call these functions.
"""
import json
import re
import secrets
from datetime import datetime

import payment
from order_status import ACTIVE, LABELS, can_change, next_statuses, tracking_steps
from pricing import OrderError, estimate_minutes, quote

MAX_PAYMENT_ATTEMPTS = 3
PHONE_PATTERN = r"1\d{10}"  # a mainland China mobile number: 11 digits starting with 1


def now():
    return datetime.now().isoformat(timespec="seconds")


def new_order_no():
    """A short order number that is easy to read out, e.g. QB-7K3F9A."""
    return "QB-" + secrets.token_hex(3).upper()


def clean_phone(phone):
    return re.sub(r"[\s-]", "", phone or "")


def add_history(db, order_id, status, changed_by):
    """Write down every status change, so the order has a full history."""
    db.execute("INSERT INTO status_history (order_id, status, changed_by, changed_at) VALUES (?, ?, ?, ?)",
               (order_id, status, changed_by, now()))


# ---------- UC-01 Place order ----------

def place_order(db, cart, fulfilment, name, phone, address="", note="", promo_code=""):
    """Check the cart and customer details, then save the order as PENDING_PAYMENT."""
    bill = quote(db, cart, fulfilment, promo_code)

    name = (name or "").strip()
    phone = clean_phone(phone)
    address = (address or "").strip()
    if not 1 <= len(name) <= 40:
        raise OrderError("Enter your name (up to 40 characters).")
    if not re.fullmatch(PHONE_PATTERN, phone):
        raise OrderError("Enter an 11-digit mobile number starting with 1.")
    if fulfilment == "DELIVERY" and len(address) < 6:
        raise OrderError("Enter a delivery address (building, street and room).")
    if fulfilment == "PICKUP":
        address = None
    note = (note or "").strip()[:200] or None

    order_no = new_order_no()
    with db:  # save the order and its lines together, or not at all
        order_id = db.execute(
            """INSERT INTO orders (order_no, customer_name, phone, fulfilment, address, note, subtotal,
                   delivery_fee, discount, total, promo_code, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_PAYMENT', ?, ?)""",
            (order_no, name, phone, fulfilment, address, note, bill["subtotal"], bill["delivery_fee"],
             bill["discount"], bill["total"], bill["promo_code"], now(), now())).lastrowid
        for line in bill["lines"]:
            db.execute(
                """INSERT INTO order_items (order_id, item_id, name, options, quantity, unit_price, line_total)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (order_id, line["item_id"], line["name"], json.dumps(line["options"]), line["quantity"],
                 line["unit_price"], line["line_total"]))
        add_history(db, order_id, "PENDING_PAYMENT", "customer")
    return order_no


def find_order(db, order_no, phone=None):
    """Find an order by number. When a phone is given it must match too.

    The message is the same for "no such order" and "wrong phone", so
    nobody can guess other people's order numbers.
    """
    order = db.execute("SELECT * FROM orders WHERE order_no = ?", ((order_no or "").upper(),)).fetchone()
    if order is None or (phone is not None and order["phone"] != clean_phone(phone)):
        raise OrderError("No order matches that order number and phone number.", 404)
    return order


# ---------- UC-02 Pay for order ----------

def pay_order(db, order_no, phone, method, card_number="", expiry="", cvv="", confirmed=False):
    """Send the order total to the pretend payment service and record the result.

    WeChat Pay, Alipay and card orders become PAID. A cash order goes to the
    kitchen too, but its payment stays DUE until staff hand the food over.
    """
    order = find_order(db, order_no, phone)
    if order["status"] != "PENDING_PAYMENT":
        raise OrderError("This order has already been paid or cancelled.", 409)

    result = payment.charge(method, order["total"], card_number, expiry, cvv, confirmed=confirmed)
    attempts = order["payment_attempts"] + 1

    with db:
        if not result["approved"]:
            cancel = attempts >= MAX_PAYMENT_ATTEMPTS
            new_status = "CANCELLED" if cancel else "PENDING_PAYMENT"
            db.execute("UPDATE orders SET payment_attempts = ?, payment_status = 'FAILED', status = ?,"
                       " updated_at = ? WHERE id = ?", (attempts, new_status, now(), order["id"]))
            if cancel:
                add_history(db, order["id"], "CANCELLED", "system (payment failed 3 times)")
            result["attempts_left"] = MAX_PAYMENT_ATTEMPTS - attempts
            return result

        payment_status = "PAID" if result["paid"] else "DUE"
        db.execute("UPDATE orders SET payment_attempts = ?, payment_status = ?, payment_method = ?,"
                   " payment_ref = ?, status = 'RECEIVED', updated_at = ? WHERE id = ?",
                   (attempts, payment_status, result["label"], result["reference"], now(), order["id"]))
        add_history(db, order["id"], "RECEIVED", "payment service" if result["paid"] else "customer (cash)")
    return result


# ---------- UC-03 Track order ----------

def order_details(db, order):
    """Everything a page needs to show one order."""
    details = dict(order)
    details["status_label"] = LABELS[order["status"]]
    details["lines"] = []
    for row in db.execute("SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order["id"],)):
        line = dict(row)
        line["options"] = json.loads(row["options"])
        details["lines"].append(line)
    details["history"] = [dict(h) for h in db.execute(
        "SELECT status, changed_by, changed_at FROM status_history WHERE order_id = ? ORDER BY id",
        (order["id"],))]
    quantity = sum(line["quantity"] for line in details["lines"])
    details["minutes"] = estimate_minutes(quantity, order["fulfilment"])
    details["steps"] = tracking_steps(order["fulfilment"])
    details["can_cancel"] = order["status"] in ("PENDING_PAYMENT", "RECEIVED")
    # Buttons for the kitchen. "RECEIVED" is only ever set by a successful payment.
    details["next"] = [s for s in next_statuses(order["fulfilment"], order["status"]) if s != "RECEIVED"]
    return details


def track_order(db, order_no, phone):
    return order_details(db, find_order(db, order_no, phone))


def payment_after_cancel(payment_status):
    """Paid orders are refunded. Cash that was never handed over is simply no longer due."""
    return {"PAID": "REFUNDED", "DUE": "UNPAID"}.get(payment_status, payment_status)


def cancel_by_customer(db, order_no, phone):
    """A customer may cancel only before the kitchen starts cooking."""
    order = find_order(db, order_no, phone)
    if not can_change(order["fulfilment"], order["status"], "CANCELLED"):
        raise OrderError("The kitchen has already started this order, so it can no longer be cancelled.", 409)
    payment_status = payment_after_cancel(order["payment_status"])
    with db:
        db.execute("UPDATE orders SET status = 'CANCELLED', payment_status = ?, updated_at = ? WHERE id = ?",
                   (payment_status, now(), order["id"]))
        add_history(db, order["id"], "CANCELLED", "customer")


# ---------- UC-04 Update preparation status (staff) ----------

def update_status(db, order_no, new_status, staff_name):
    """Move an order one step forward. Wrong jumps are refused."""
    order = find_order(db, order_no)
    if new_status == "RECEIVED" or not can_change(order["fulfilment"], order["status"], new_status):
        raise OrderError(f"Order {order['order_no']} cannot go from "
                         f"\"{LABELS[order['status']]}\" to \"{LABELS.get(new_status, new_status)}\".", 409)
    payment_status = order["payment_status"]
    if new_status == "CANCELLED":
        payment_status = payment_after_cancel(payment_status)
    elif new_status == "COMPLETED" and payment_status == "DUE":
        payment_status = "PAID"  # the cash was taken when the food was handed over
    with db:
        db.execute("UPDATE orders SET status = ?, payment_status = ?, updated_at = ? WHERE id = ?",
                   (new_status, payment_status, now(), order["id"]))
        add_history(db, order["id"], new_status, staff_name)


def active_orders(db):
    """Orders the kitchen is working on, oldest first."""
    marks = ",".join("?" for _ in ACTIVE)
    rows = db.execute(f"SELECT * FROM orders WHERE status IN ({marks}) ORDER BY created_at, id", ACTIVE)
    return [order_details(db, row) for row in rows]


# ---------- Manager pages ----------

def sales_summary(db, day=None):
    """Paid orders, takings and best sellers for one day (today by default)."""
    day = day or datetime.now().date().isoformat()
    paid = db.execute("SELECT COUNT(*), COALESCE(SUM(total), 0) FROM orders"
                      " WHERE payment_status = 'PAID' AND substr(created_at, 1, 10) = ?", (day,)).fetchone()
    by_status = db.execute("SELECT status, COUNT(*) AS n FROM orders WHERE substr(created_at, 1, 10) = ?"
                           " GROUP BY status", (day,)).fetchall()
    top_items = db.execute(
        """SELECT oi.name, SUM(oi.quantity) AS qty FROM order_items oi JOIN orders o ON o.id = oi.order_id
           WHERE o.payment_status = 'PAID' AND substr(o.created_at, 1, 10) = ?
           GROUP BY oi.name ORDER BY qty DESC LIMIT 5""", (day,)).fetchall()
    # "Credit card ending 4242" and "Credit card ending 1111" both count as Credit card.
    by_method = db.execute(
        """SELECT CASE WHEN payment_method LIKE 'Credit card%' THEN 'Credit card' ELSE payment_method END AS method,
                  COUNT(*) AS n, SUM(total) AS takings
           FROM orders WHERE payment_status = 'PAID' AND substr(created_at, 1, 10) = ?
           GROUP BY method ORDER BY takings DESC""", (day,)).fetchall()
    return {"day": day, "paid_orders": paid[0], "revenue": paid[1],
            "by_method": [(r["method"], r["n"], r["takings"]) for r in by_method],
            "by_status": [(LABELS[r["status"]], r["n"]) for r in by_status],
            "top_items": [(r["name"], r["qty"]) for r in top_items]}
