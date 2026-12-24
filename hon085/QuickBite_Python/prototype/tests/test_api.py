"""Tests for the JSON addresses that the mobile app uses (api.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import create_app  # noqa: E402
from tests.helpers import item_id, option_id  # noqa: E402

BURGER = "Firecracker Spicy Burger"
PHONE = "13800138000"


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(":memory:")
        self.client = self.app.test_client()
        db = self.app.db
        self.cart = [{"item_id": item_id(db, BURGER), "quantity": 2, "option_ids": [option_id(db, BURGER, "Mild")]}]

    def place(self, **changes):
        order = {"cart": self.cart, "fulfilment": "PICKUP", "name": "Wang Fang", "phone": PHONE, **changes}
        return self.client.post("/api/orders", json=order)

    def track(self, order_no, phone=PHONE):
        return self.client.get(f"/api/orders/{order_no}", headers={"X-Customer-Phone": phone})

    def pay(self, order_no, method, **details):
        return self.client.post(f"/api/orders/{order_no}/pay", json={"phone": PHONE, "method": method, **details})

    def test_at01_menu_has_items_options_and_payment_methods(self):
        """AT-01 the menu lists categories, options and the four payment methods"""
        data = self.client.get("/api/menu").get_json()
        self.assertEqual(len(data["categories"]), 6)
        self.assertEqual(sum(len(c["items"]) for c in data["categories"]), 16)
        self.assertEqual(set(data["payment_methods"]), {"WECHAT", "ALIPAY", "CARD", "CASH"})

    def test_at02_quote_uses_the_same_price_rules(self):
        """AT-02 a quote uses the same price rules as the website"""
        bill = self.client.post("/api/quote", json={"cart": self.cart, "fulfilment": "DELIVERY",
                                                    "promo_code": "STUDENT10"}).get_json()
        self.assertEqual((bill["subtotal"], bill["delivery_fee"], bill["discount"], bill["total"]),
                         (4200, 600, 420, 4380))

    def test_at03_phone_order_reaches_the_kitchen_board(self):
        """AT-03 an order placed on the phone appears on the kitchen board"""
        response = self.place(note="No cutlery")
        self.assertEqual(response.status_code, 201)
        order_no = response.get_json()["order_no"]
        self.assertTrue(self.pay(order_no, "WECHAT", confirmed=True).get_json()["approved"])
        self.client.post("/staff/login", data={"username": "staff", "password": "staff123"})
        board = self.client.get("/staff").get_data(as_text=True)
        self.assertIn(order_no, board)
        self.assertIn("No cutlery", board)

    def test_at04_each_payment_method_works(self):
        """AT-04 all four payment methods work through the API"""
        details = {"WECHAT": {"confirmed": True}, "ALIPAY": {"confirmed": True}, "CASH": {},
                   "CARD": {"card_number": "4242424242424242", "expiry": "12/30", "cvv": "123"}}
        for method, extra in details.items():
            order_no = self.place().get_json()["order_no"]
            self.pay(order_no, method, **extra)
            order = self.track(order_no).get_json()
            self.assertEqual(order["status"], "RECEIVED", method)
            self.assertEqual(order["payment_status"], "DUE" if method == "CASH" else "PAID")

    def test_at05_order_needs_the_matching_phone(self):
        """AT-05 reading, paying and cancelling all need the matching phone number"""
        order_no = self.place().get_json()["order_no"]
        self.assertEqual(self.track(order_no, "13900000000").status_code, 404)
        self.assertEqual(self.client.get(f"/api/orders/{order_no}").status_code, 404)
        self.assertEqual(self.client.post(f"/api/orders/{order_no}/cancel", json={}).status_code, 404)
        self.assertEqual(self.client.post(f"/api/orders/{order_no}/pay", json={"method": "CASH"}).status_code, 404)
        self.assertEqual(self.track(order_no).get_json()["status"], "PENDING_PAYMENT")

    def test_at06_bad_requests_get_a_clear_error(self):
        """AT-06 bad requests are answered with a 400 error and a message, never a crash"""
        bad_carts = [None, "burger", [1], [{}], [{"item_id": "1", "quantity": 1}],
                     [{"item_id": 10**30, "quantity": 1}], [{"item_id": 4, "quantity": True, "option_ids": []}], []]
        for cart in bad_carts:
            response = self.place(cart=cart)
            self.assertEqual(response.status_code, 400, cart)
            self.assertTrue(response.get_json()["error"])
        self.assertEqual(self.client.post("/api/quote", data="not json").status_code, 400)
        self.assertEqual(self.place(phone=12345).status_code, 400)

    def test_at07_cancel_before_cooking(self):
        """AT-07 an order can be cancelled from the phone before cooking starts"""
        order_no = self.place().get_json()["order_no"]
        self.pay(order_no, "ALIPAY", confirmed=True)
        order = self.client.post(f"/api/orders/{order_no}/cancel", json={"phone": PHONE}).get_json()
        self.assertEqual((order["status"], order["payment_status"]), ("CANCELLED", "REFUNDED"))


if __name__ == "__main__":
    unittest.main()
