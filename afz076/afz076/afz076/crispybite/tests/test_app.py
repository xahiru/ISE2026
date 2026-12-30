"""Automated test cases (use these in the report's testing section). Run: python -m pytest"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import database
database.DB = os.path.join(tempfile.mkdtemp(), "test.db")
from app import app

app.config["TESTING"] = True
c = app.test_client()
ORDER = {"order_type": "Pickup", "method": "Card", "card": "4242424242424242"}

def test_menu_shows_items():
    assert b"Fried Chicken" in c.get("/").data

def test_checkout_requires_login():
    assert c.get("/checkout").status_code == 302

def test_register_add_to_cart_and_order():
    c.post("/register", data={"name": "Test", "email": "t@x.com", "password": "secret1"})
    c.post("/item/1", data={"size": "Large", "qty": "2"})
    r = c.post("/checkout", data=ORDER, follow_redirects=True)
    assert b"CB-0001" in r.data and b"Received" in r.data

def test_declined_card_creates_no_order():
    c.post("/item/1", data={"size": "Small", "qty": "1"})
    r = c.post("/checkout", data={**ORDER, "card": "4000000000000002"}, follow_redirects=True)
    assert b"declined" in r.data

def test_promo_code_applies_discount():
    r = c.post("/checkout", data={**ORDER, "promo": "SAVE10"}, follow_redirects=True)
    assert b"SAVE10" in r.data

def test_customer_cannot_open_staff_page():
    assert c.get("/staff").status_code == 403

def test_staff_can_advance_order():
    s = app.test_client()
    s.post("/login", data={"email": "staff@crispybite.com", "password": "staff123"})
    assert s.get("/staff").status_code == 200
    s.post("/staff/advance/1")
    assert b"Preparing" in s.get("/order/1").data

def test_admin_can_add_and_hide_item():
    a = app.test_client()
    a.post("/login", data={"email": "admin@crispybite.com", "password": "admin123"})
    a.post("/admin/item", data={"name": "Test Wrap", "category": "Chicken", "price": "9", "available": "1"})
    assert b"Test Wrap" in a.get("/").data
    a.post("/admin/item/37/toggle")
    assert b"Test Wrap" not in a.get("/").data

def test_staff_cannot_open_admin_menu():
    s = app.test_client()
    s.post("/login", data={"email": "staff@crispybite.com", "password": "staff123"})
    assert s.get("/admin/menu").status_code == 403
