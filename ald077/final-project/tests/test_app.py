"""
Automated test cases for QuickBite.   Run with:   python -m pytest -v
Each test name starts with its test-case ID (TC01, TC02, ...) as used in the report.
"""
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db                     # noqa: E402
from app import app as flask_app   # noqa: E402


@pytest.fixture
def client():
    fd, path = tempfile.mkstemp(suffix=".db")
    flask_app.config.update(TESTING=True, DATABASE=path)
    with flask_app.app_context():
        db.init_db()
    with flask_app.test_client() as c:
        yield c
    os.close(fd)
    os.remove(path)


def login(client, email, password="demo123"):
    client.get("/logout")
    return client.post("/login", data={"email": email, "password": password})


def menu_item_id(name):
    with flask_app.app_context():
        return db.query("SELECT id FROM menu_items WHERE name = ?", (name,), one=True)["id"]


def order_row(oid):
    with flask_app.app_context():
        return db.query("SELECT * FROM orders WHERE id = ?", (oid,), one=True)


def place_noodle_order(client, payment="card", card="4242 4242 4242 4242"):
    """Customer orders 2 stir-fried noodles from Lanzhou Noodle Bar. Returns the new order id."""
    login(client, "customer@demo.com")
    item = menu_item_id("Beef Stir-fried Noodles")
    client.post("/cart/add", data={"item_id": item})
    client.post("/cart/add", data={"item_id": item})
    r = client.post("/checkout", data={"address": "Dorm 5, Room 301", "payment_method": payment,
                                       "card_number": card})
    assert r.status_code == 302
    return int(r.headers["Location"].rstrip("/").split("/")[-1])


# ---------------- FR1: accounts ----------------
def test_TC01_register_new_customer(client):
    r = client.post("/register", data={"name": "Test User", "email": "new@test.com",
                                       "password": "secret1", "role": "customer"})
    assert r.status_code == 302 and r.headers["Location"] == "/"
    with flask_app.app_context():
        user = db.query("SELECT * FROM users WHERE email = 'new@test.com'", one=True)
    assert user["role"] == "customer"
    assert user["password_hash"] != "secret1"          # password is hashed, not stored as text


def test_TC02_register_rejects_duplicate_email_and_short_password(client):
    r = client.post("/register", data={"name": "X Y", "email": "customer@demo.com",
                                       "password": "123", "role": "customer"})
    assert r.status_code == 400
    assert b"at least 6 characters" in r.data


def test_TC03_login_wrong_password(client):
    r = login(client, "customer@demo.com", "wrong")
    assert r.status_code == 401
    assert b"Incorrect email or password" in r.data


def test_TC04_login_success_redirects_by_role(client):
    assert login(client, "customer@demo.com").headers["Location"] == "/"
    assert client.get("/").headers["Location"] == "/home"
    login(client, "noodle@demo.com")
    assert client.get("/").headers["Location"] == "/restaurant/orders"
    login(client, "rider@demo.com")
    assert client.get("/").headers["Location"] == "/rider/jobs"


def test_TC05_pages_are_protected_by_role(client):
    assert client.get("/home").status_code == 302                 # not logged in -> login page
    login(client, "customer@demo.com")
    assert client.get("/restaurant/orders").status_code == 403    # customer can't open restaurant page
    assert client.get("/rider/jobs").status_code == 403


# ---------------- FR2 / FR3: browse and cart ----------------
def test_TC06_search_restaurants_by_dish(client):
    login(client, "customer@demo.com")
    r = client.get("/home?q=pizza")
    assert b"Pizza Corner" in r.data and b"Burger House" not in r.data


def test_TC07_cart_add_and_remove(client):
    login(client, "customer@demo.com")
    item = menu_item_id("French Fries")
    client.post("/cart/add", data={"item_id": item})
    client.post("/cart/add", data={"item_id": item})
    with client.session_transaction() as s:
        assert s["cart"] == {str(item): 2}
    client.post("/cart/update", data={"item_id": item, "action": "remove"})
    with client.session_transaction() as s:
        assert s["cart"] == {}


def test_TC08_cart_only_holds_one_restaurant(client):
    login(client, "customer@demo.com")
    client.post("/cart/add", data={"item_id": menu_item_id("French Fries")})
    client.post("/cart/add", data={"item_id": menu_item_id("Egg Fried Rice")})
    with client.session_transaction() as s:
        assert list(s["cart"]) == [str(menu_item_id("Egg Fried Rice"))]


# ---------------- FR4: checkout and payment ----------------
def test_TC09_place_order_with_card(client):
    oid = place_noodle_order(client)
    order = order_row(oid)
    assert order["status"] == "PENDING"
    assert order["payment_status"] == "PAID"
    assert order["total"] == 22 * 2 + 3                # subtotal + delivery fee
    with client.session_transaction() as s:
        assert s["cart"] == {}                         # cart emptied after ordering


def test_TC10_declined_card_does_not_create_order(client):
    login(client, "customer@demo.com")
    client.post("/cart/add", data={"item_id": menu_item_id("Beef Stir-fried Noodles")})
    with flask_app.app_context():
        before = db.query("SELECT COUNT(*) AS n FROM orders", one=True)["n"]
    r = client.post("/checkout", data={"address": "Dorm 5", "payment_method": "card",
                                       "card_number": "4000 0000 0000 0002"})
    assert r.status_code == 400 and b"declined" in r.data
    with flask_app.app_context():
        assert db.query("SELECT COUNT(*) AS n FROM orders", one=True)["n"] == before


def test_TC11_minimum_order_is_enforced(client):
    login(client, "customer@demo.com")
    client.post("/cart/add", data={"item_id": menu_item_id("Tomato Basil Soup")})   # ¥15, minimum is ¥40
    r = client.post("/checkout", data={"address": "Dorm 5", "payment_method": "cash"})
    assert r.status_code == 400 and b"minimum order" in r.data


def test_TC12_closed_restaurant_cannot_receive_orders(client):
    login(client, "customer@demo.com")
    client.post("/cart/add", data={"item_id": menu_item_id("Rainbow Salad")})   # Green Bowl is closed
    r = client.post("/checkout", data={"address": "Dorm 5", "payment_method": "cash"})
    assert r.status_code == 400 and b"closed" in r.data


# ---------------- FR5 - FR8: full order life cycle ----------------
def test_TC13_full_order_life_cycle(client):
    oid = place_noodle_order(client, payment="cash")
    assert order_row(oid)["payment_status"] == "UNPAID"

    login(client, "noodle@demo.com")
    client.post(f"/restaurant/orders/{oid}/accept")
    client.post(f"/restaurant/orders/{oid}/prepare")

    login(client, "rider@demo.com")
    client.post(f"/rider/orders/{oid}/take")
    client.post(f"/rider/orders/{oid}/pickup")                 # too early: food not ready
    assert order_row(oid)["status"] == "PREPARING"

    login(client, "noodle@demo.com")
    client.post(f"/restaurant/orders/{oid}/ready")

    login(client, "rider@demo.com")
    client.post(f"/rider/orders/{oid}/pickup")
    client.post(f"/rider/orders/{oid}/deliver")
    order = order_row(oid)
    assert order["status"] == "DELIVERED"
    assert order["payment_status"] == "PAID"                   # cash collected

    with flask_app.app_context():
        steps = [h["status"] for h in db.query(
            "SELECT status FROM order_status_history WHERE order_id = ? ORDER BY id", (oid,))]
    assert steps == ["PENDING", "ACCEPTED", "PREPARING", "READY", "PICKED_UP", "DELIVERED"]


def test_TC14_restaurant_reject_refunds_card_payment(client):
    oid = place_noodle_order(client)
    login(client, "noodle@demo.com")
    client.post(f"/restaurant/orders/{oid}/reject")
    order = order_row(oid)
    assert order["status"] == "REJECTED" and order["payment_status"] == "REFUNDED"


def test_TC15_other_restaurant_cannot_change_order(client):
    oid = place_noodle_order(client)
    login(client, "pizza@demo.com")
    assert client.post(f"/restaurant/orders/{oid}/accept").status_code == 404
    assert order_row(oid)["status"] == "PENDING"


def test_TC16_two_riders_cannot_take_the_same_job(client):
    oid = place_noodle_order(client)
    login(client, "noodle@demo.com")
    client.post(f"/restaurant/orders/{oid}/accept")
    login(client, "rider@demo.com")
    client.post(f"/rider/orders/{oid}/take")
    login(client, "rider2@demo.com")
    r = client.post(f"/rider/orders/{oid}/take", follow_redirects=True)
    assert b"another rider already took" in r.data
    with flask_app.app_context():
        rider1 = db.query("SELECT id FROM users WHERE email = 'rider@demo.com'", one=True)["id"]
    assert order_row(oid)["rider_id"] == rider1


# ---------------- FR9 / FR10: cancel and rate ----------------
def test_TC17_customer_can_cancel_only_pending_orders(client):
    oid = place_noodle_order(client)
    client.post(f"/orders/{oid}/cancel")
    assert order_row(oid)["status"] == "CANCELLED"

    oid2 = place_noodle_order(client)
    login(client, "noodle@demo.com")
    client.post(f"/restaurant/orders/{oid2}/accept")
    login(client, "customer@demo.com")
    client.post(f"/orders/{oid2}/cancel")
    assert order_row(oid2)["status"] == "ACCEPTED"


def test_TC18_customer_cannot_see_other_customers_orders(client):
    oid = place_noodle_order(client)
    client.get("/logout")
    client.post("/register", data={"name": "Other", "email": "other@test.com",
                                   "password": "secret1", "role": "customer"})
    assert client.get(f"/orders/{oid}").status_code == 403


def test_TC19_restaurant_adds_menu_item(client):
    login(client, "noodle@demo.com")
    r = client.post("/restaurant/menu/new", data={"name": "Spring Rolls", "price": "16", "category": "Sides",
                                                  "image": "img/food/dumplings.webp", "is_available": "1"})
    assert r.status_code == 302
    with flask_app.app_context():
        item = db.query("SELECT * FROM menu_items WHERE name = 'Spring Rolls'", one=True)
    assert item["image"] == "img/food/dumplings.webp" and item["price"] == 16
    r = client.post("/restaurant/menu/new", data={"name": "Bad", "price": "-3"})
    assert r.status_code == 400


def test_TC20_restaurant_uploads_dish_photo(client, tmp_path):
    import io
    flask_app.config["UPLOAD_FOLDER"] = str(tmp_path)
    login(client, "noodle@demo.com")
    photo = (io.BytesIO(b"fake image bytes"), "my dish.jpg")
    r = client.post("/restaurant/menu/new", content_type="multipart/form-data",
                    data={"name": "House Special", "price": "30", "photo": photo, "is_available": "1"})
    assert r.status_code == 302
    with flask_app.app_context():
        item = db.query("SELECT * FROM menu_items WHERE name = 'House Special'", one=True)
    assert item["image"].startswith("uploads/") and item["image"].endswith("my_dish.jpg")
    bad = (io.BytesIO(b"x"), "virus.exe")
    r = client.post("/restaurant/menu/new", content_type="multipart/form-data",
                    data={"name": "Bad Photo", "price": "10", "photo": bad})
    assert r.status_code == 400 and b"JPG, PNG or WEBP" in r.data
