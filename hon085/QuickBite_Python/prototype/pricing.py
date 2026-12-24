"""Price rules. The server always works out the price itself from the
database, so a customer cannot change what they pay by editing the page.
"""

DELIVERY_FEE = 600        # ¥6.00 in fen
DELIVERY_MINIMUM = 3000   # delivery needs at least ¥30.00 of food
MAX_QUANTITY = 20         # most of one item in a single cart line
PROMO_CODES = {
    "STUDENT10": {"percent": 10, "max_discount": 2000, "label": "10% student discount (max ¥20)"},
}


class OrderError(Exception):
    """A problem the customer or staff member can fix, with a clear message.

    status is the HTTP status code the web page should answer with
    (400 = bad input, 404 = not found, 409 = not allowed right now).
    """

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def yuan(fen):
    """Turn a price in fen into text for the page, e.g. 2150 -> '¥21.50'."""
    return f"¥{fen / 100:.2f}"


def load_item(db, item_id):
    """Read one menu item with its option groups and options, or None."""
    row = db.execute("SELECT * FROM menu_items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        return None
    item = dict(row)
    item["groups"] = []
    for g in db.execute("SELECT * FROM option_groups WHERE item_id = ? ORDER BY id", (item_id,)):
        group = dict(g)
        group["options"] = [dict(o) for o in
                            db.execute("SELECT * FROM options WHERE group_id = ? ORDER BY id", (g["id"],))]
        item["groups"].append(group)
    return item


def price_line(db, line):
    """Check one cart line and work out its price.

    line looks like {"item_id": 4, "quantity": 2, "option_ids": [11, 15]}.
    Returns the line with its name, chosen options and prices filled in.
    """
    item = load_item(db, line["item_id"])
    if item is None:
        raise OrderError("That menu item does not exist.")
    if not item["is_available"]:
        raise OrderError(f"{item['name']} is sold out right now.", 409)

    quantity = line["quantity"]
    if not isinstance(quantity, int) or quantity < 1 or quantity > MAX_QUANTITY:
        raise OrderError(f"Quantity for {item['name']} must be between 1 and {MAX_QUANTITY}.")

    chosen = set(line.get("option_ids", []))
    unit_price = item["price"]
    picked = []
    for group in item["groups"]:
        in_group = [o for o in group["options"] if o["id"] in chosen]
        if len(in_group) < group["min_select"]:
            raise OrderError(f"Choose {group['name'].lower()} for {item['name']}.")
        if len(in_group) > group["max_select"]:
            raise OrderError(f"Choose at most {group['max_select']} for {group['name'].lower()}.")
        for option in in_group:
            unit_price += option["extra_price"]
            picked.append(option["name"])
            chosen.discard(option["id"])
    if chosen:  # an option id that belongs to a different item
        raise OrderError(f"Some options do not belong to {item['name']}.")

    return {"item_id": item["id"], "name": item["name"], "options": picked, "quantity": quantity,
            "unit_price": unit_price, "line_total": unit_price * quantity}


def quote(db, cart, fulfilment, promo_code=""):
    """Work out the full bill for a cart: lines, subtotal, fee, discount and total."""
    if not cart:
        raise OrderError("Your cart is empty.")
    if fulfilment not in ("PICKUP", "DELIVERY"):
        raise OrderError("Choose pickup or delivery.")

    lines = [price_line(db, line) for line in cart]
    subtotal = sum(line["line_total"] for line in lines)

    delivery_fee = 0
    if fulfilment == "DELIVERY":
        if subtotal < DELIVERY_MINIMUM:
            raise OrderError(f"Delivery needs a minimum order of {yuan(DELIVERY_MINIMUM)}.")
        delivery_fee = DELIVERY_FEE

    discount = 0
    code = (promo_code or "").strip().upper()
    if code:
        promo = PROMO_CODES.get(code)
        if promo is None:
            raise OrderError(f"Promo code {code} is not valid.")
        discount = min(subtotal * promo["percent"] // 100, promo["max_discount"])

    return {"lines": lines, "subtotal": subtotal, "delivery_fee": delivery_fee,
            "discount": discount, "promo_code": code or None,
            "total": subtotal + delivery_fee - discount}


def estimate_minutes(total_quantity, fulfilment):
    """Rough waiting time: 8 minutes, plus 1 per item, plus 20 for delivery."""
    return 8 + total_quantity + (20 if fulfilment == "DELIVERY" else 0)
