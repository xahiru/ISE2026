"""Integration tests: they use the real web pages through Flask's test client,
the same way a browser would, with a fresh in-memory database for each test.
"""
import os
import re
import socket
import sys
import threading
import unittest
import urllib.request

from werkzeug.serving import WSGIRequestHandler, make_server

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import orders  # noqa: E402
from app import create_app  # noqa: E402
from tests.helpers import item_id, option_id  # noqa: E402

BURGER = "Firecracker Spicy Burger"
GOOD_CARD = {"method": "CARD", "card_number": "4242 4242 4242 4242", "expiry": "12/30", "cvv": "123"}
BAD_CARD = {"method": "CARD", "card_number": "4000 0000 0000 0002", "expiry": "12/30", "cvv": "123"}
CUSTOMER = {"fulfilment": "PICKUP", "name": "Wang Fang", "phone": "13800138000"}


class QuietHandler(WSGIRequestHandler):
    def log(self, *args):
        """Keep the test output clean."""


class AppTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(":memory:")
        self.app.testing = True
        self.client = self.app.test_client()
        self.db = self.app.db

    # --- small helpers ---

    def query(self, sql, *args):
        """Run SQL on the app's database and return the first row."""
        return self.db.execute(sql, args).fetchone()

    def ids(self, item, *options):
        return item_id(self.db, item), [option_id(self.db, item, o) for o in options]

    def add_burgers(self, quantity=1):
        burger, (mild,) = self.ids(BURGER, "Mild")
        group = self.query("SELECT group_id FROM options WHERE id = ?", mild)["group_id"]
        return self.client.post(f"/item/{burger}", data={f"group-{group}": mild, "quantity": quantity})

    def place(self, **changes):
        """Add a burger and check out. Returns the new order number."""
        self.add_burgers(changes.pop("quantity", 1))
        response = self.client.post("/checkout", data={**CUSTOMER, **changes})
        match = re.search(r"/pay/(QB-[0-9A-F]{6})", response.headers.get("Location", ""))
        return match.group(1) if match else None

    def status(self, order_no):
        return self.query("SELECT status, payment_status FROM orders WHERE order_no = ?", order_no)

    def login(self, username, password):
        return self.client.post("/staff/login", data={"username": username, "password": password})

    def move(self, order_no, new_status):
        return self.client.post(f"/staff/orders/{order_no}/status", data={"status": new_status},
                                follow_redirects=True)

    # --- tests ---

    def test_it01_menu_lists_items_and_prices(self):
        """IT-01 menu lists categories, items and prices"""
        page = self.client.get("/").get_data(as_text=True)
        for text in ("Fried chicken", "Burgers", "Desserts", BURGER, "¥21.00"):
            self.assertIn(text, page)
        burger, _ = self.ids(BURGER)
        self.assertIn("Spice level", self.client.get(f"/item/{burger}").get_data(as_text=True))

    def test_it02_server_works_out_the_price(self):
        """IT-02 server recalculates the price and ignores a price sent by the browser"""
        order_no = self.place(total="1", subtotal="1", quantity=2)
        self.assertEqual(self.query("SELECT total FROM orders WHERE order_no = ?", order_no)["total"], 4200)

    def test_it03_checkout_checks_customer_details(self):
        """IT-03 placing an order checks the name, phone and delivery address"""
        self.add_burgers(2)
        bad = [{"name": ""}, {"phone": "12345"}, {"fulfilment": "DELIVERY", "address": ""}]
        for change in bad:
            response = self.client.post("/checkout", data={**CUSTOMER, **change}, follow_redirects=True)
            self.assertIn("Your cart", response.get_data(as_text=True))
        self.assertIsNone(self.query("SELECT id FROM orders"))

    def test_it04_approved_payment_moves_order_to_received(self):
        """IT-04 approved payment moves the order to RECEIVED"""
        order_no = self.place()
        page = self.client.post(f"/pay/{order_no}", data=GOOD_CARD, follow_redirects=True).get_data(as_text=True)
        self.assertIn("Payment approved", page)
        self.assertEqual(tuple(self.status(order_no)), ("RECEIVED", "PAID"))

    def test_it05_declines_and_three_failures_cancel(self):
        """IT-05 declined payment keeps the order unpaid; three failures cancel it"""
        order_no = self.place()
        page = self.client.post(f"/pay/{order_no}", data=BAD_CARD, follow_redirects=True).get_data(as_text=True)
        self.assertIn("2 more tries", page)
        self.assertEqual(self.status(order_no)["status"], "PENDING_PAYMENT")
        self.client.post(f"/pay/{order_no}", data=BAD_CARD)
        self.client.post(f"/pay/{order_no}", data=BAD_CARD)
        self.assertEqual(self.status(order_no)["status"], "CANCELLED")

    def test_it06_order_cannot_be_paid_twice(self):
        """IT-06 an order cannot be paid twice"""
        order_no = self.place()
        self.client.post(f"/pay/{order_no}", data=GOOD_CARD)
        response = self.client.post(f"/pay/{order_no}", data=GOOD_CARD)
        self.assertIn(f"/track/{order_no}", response.headers["Location"])
        self.assertEqual(self.query("SELECT payment_attempts FROM orders")["payment_attempts"], 1)

    def test_it07_tracking_needs_matching_phone(self):
        """IT-07 tracking needs the matching phone number"""
        order_no = self.place()
        other = self.app.test_client()  # a different browser with no saved orders
        self.assertEqual(other.post("/track", data={"order_no": order_no, "phone": "13900000000"}).status_code, 404)
        self.assertIn("/track/", other.post("/track", data={"order_no": order_no, "phone": "13800138000"})
                      .headers["Location"])
        self.assertIn(order_no, other.get(f"/track/{order_no}").get_data(as_text=True))

    def test_it08_cancel_before_preparation_refunds(self):
        """IT-08 customer can cancel before preparation and is refunded"""
        order_no = self.place()
        self.client.post(f"/pay/{order_no}", data=GOOD_CARD)
        self.client.post(f"/track/{order_no}/cancel")
        self.assertEqual(tuple(self.status(order_no)), ("CANCELLED", "REFUNDED"))

    def test_it09_staff_pages_need_sign_in(self):
        """IT-09 staff pages need a signed-in user; a wrong password is refused"""
        self.assertIn("/staff/login", self.client.get("/staff").headers["Location"])
        self.assertEqual(self.login("staff", "wrong").status_code, 401)
        self.assertEqual(self.login("staff", "staff123").status_code, 302)
        self.assertEqual(self.client.get("/staff").status_code, 200)

    def test_it10_kitchen_moves_pickup_order_to_completed(self):
        """IT-10 kitchen staff moves a pickup order through its whole life cycle"""
        order_no = self.place()
        self.client.post(f"/pay/{order_no}", data=GOOD_CARD)
        self.login("staff", "staff123")
        self.assertIn(order_no, self.client.get("/staff").get_data(as_text=True))
        for step in ("PREPARING", "READY", "COMPLETED"):
            self.move(order_no, step)
            self.assertEqual(self.status(order_no)["status"], step)
        steps = [r[0] for r in self.db.execute(
            "SELECT status FROM status_history ORDER BY id")]
        self.assertEqual(steps, ["PENDING_PAYMENT", "RECEIVED", "PREPARING", "READY", "COMPLETED"])

    def test_it11_invalid_jumps_are_refused(self):
        """IT-11 invalid status jumps are refused"""
        order_no = self.place()
        self.client.post(f"/pay/{order_no}", data=GOOD_CARD)
        self.login("staff", "staff123")
        page = self.move(order_no, "COMPLETED").get_data(as_text=True)
        self.assertIn("cannot go from", page)
        self.move(order_no, "PREPARING")
        self.move(order_no, "CANCELLED")
        self.assertEqual(self.status(order_no)["status"], "PREPARING")

    def test_it12_delivery_goes_out_for_delivery_first(self):
        """IT-12 delivery orders go out for delivery before completion"""
        order_no = self.place(quantity=2, fulfilment="DELIVERY", address="Building 3, Room 402, Yunnan University")
        self.client.post(f"/pay/{order_no}", data=GOOD_CARD)
        self.login("staff", "staff123")
        self.move(order_no, "PREPARING")
        self.move(order_no, "READY")
        self.move(order_no, "COMPLETED")
        self.assertEqual(self.status(order_no)["status"], "READY")
        self.move(order_no, "OUT_FOR_DELIVERY")
        self.move(order_no, "COMPLETED")
        self.assertEqual(self.status(order_no)["status"], "COMPLETED")

    def test_it13_only_manager_changes_menu_and_sees_sales(self):
        """IT-13 only a manager can change menu availability and see sales"""
        burger, _ = self.ids(BURGER)
        self.login("staff", "staff123")
        self.assertEqual(self.client.get("/staff/sales").status_code, 403)
        self.assertEqual(self.client.post(f"/staff/menu/{burger}/toggle").status_code, 403)
        self.login("manager", "manager123")
        self.client.post(f"/staff/menu/{burger}/toggle")
        self.assertEqual(self.query("SELECT is_available FROM menu_items WHERE id = ?", burger)[0], 0)
        self.assertIn("Sold out", self.client.get("/").get_data(as_text=True))
        self.assertEqual(self.client.get("/staff/sales").status_code, 200)

    def test_it14_sign_out_ends_staff_session(self):
        """IT-14 signing out ends the staff session"""
        self.login("staff", "staff123")
        self.client.post("/staff/logout")
        self.assertIn("/staff/login", self.client.get("/staff").headers["Location"])

    def test_it15_sold_out_item_cannot_be_added(self):
        """IT-15 a sold-out item cannot be added to the cart and the cart shows why"""
        burger, _ = self.ids(BURGER)
        self.add_burgers()  # in the cart while still available
        self.login("manager", "manager123")
        self.client.post(f"/staff/menu/{burger}/toggle")
        self.assertEqual(self.add_burgers().status_code, 409)
        self.assertIn("sold out right now", self.client.get("/cart").get_data(as_text=True))

    def test_it16_wechat_and_alipay_use_a_qr_page(self):
        """IT-16 WeChat Pay and Alipay show a QR code and are paid when confirmed"""
        for method, name in (("WECHAT", "WeChat Pay"), ("ALIPAY", "Alipay")):
            order_no = self.place()
            page = self.client.post(f"/pay/{order_no}", data={"method": method}, follow_redirects=True)
            self.assertIn(f"Pay with {name}", page.get_data(as_text=True))
            self.assertIn("<svg", page.get_data(as_text=True))
            self.assertEqual(self.status(order_no)["status"], "PENDING_PAYMENT")  # nothing is paid yet
            self.client.post(f"/pay/{order_no}/wallet/{method}", data={"answer": "confirm"})
            self.assertEqual(tuple(self.status(order_no)), ("RECEIVED", "PAID"))
        self.assertEqual(self.client.get(f"/pay/{self.place()}/wallet/CASH").status_code, 404)

    def test_it17_cancelled_wallet_counts_as_a_failed_try(self):
        """IT-17 cancelling on the phone counts as one of the three tries"""
        order_no = self.place()
        page = self.client.post(f"/pay/{order_no}/wallet/ALIPAY", data={"answer": "cancel"}, follow_redirects=True)
        self.assertIn("2 more tries", page.get_data(as_text=True))
        self.assertEqual(tuple(self.status(order_no)), ("PENDING_PAYMENT", "FAILED"))

    def test_it18_cash_is_paid_when_the_order_is_completed(self):
        """IT-18 a cash order reaches the kitchen unpaid and becomes paid at hand-over"""
        order_no = self.place()
        self.client.post(f"/pay/{order_no}", data={"method": "CASH"})
        self.assertEqual(tuple(self.status(order_no)), ("RECEIVED", "DUE"))
        self.login("manager", "manager123")
        self.assertIn("Collect ¥21.00 in cash", self.client.get("/staff").get_data(as_text=True))
        self.assertEqual(orders.sales_summary(self.db)["revenue"], 0)  # not counted before hand-over
        for step in ("PREPARING", "READY"):
            self.move(order_no, step)
            self.assertEqual(self.status(order_no)["payment_status"], "DUE")
        self.move(order_no, "COMPLETED")
        self.assertEqual(tuple(self.status(order_no)), ("COMPLETED", "PAID"))

    def test_it19_cancelled_cash_order_is_not_refunded(self):
        """IT-19 cancelling a cash order leaves it unpaid, because there is nothing to refund"""
        order_no = self.place()
        self.client.post(f"/pay/{order_no}", data={"method": "CASH"})
        self.client.post(f"/track/{order_no}/cancel")
        self.assertEqual(tuple(self.status(order_no)), ("CANCELLED", "UNPAID"))

    def test_it20_sales_are_split_by_payment_method(self):
        """IT-20 the manager sees takings for each payment method; unpaid cash is left out"""
        self.client.post(f"/pay/{self.place()}", data=GOOD_CARD)
        self.client.post(f"/pay/{self.place()}/wallet/WECHAT", data={"answer": "confirm"})
        self.client.post(f"/pay/{self.place(quantity=2)}/wallet/WECHAT", data={"answer": "confirm"})
        self.client.post(f"/pay/{self.place()}", data={"method": "CASH"})
        summary = orders.sales_summary(self.db)
        self.assertEqual(summary["by_method"], [("WeChat Pay", 2, 6300), ("Credit card", 1, 2100)])
        self.assertEqual(summary["revenue"], 8400)

    def test_it21_idle_connection_does_not_freeze_the_server(self):
        """IT-21 a browser connection that sends nothing must not block other customers"""
        server = make_server("127.0.0.1", 0, self.app, threaded=True, request_handler=QuietHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        idle = socket.create_connection(("127.0.0.1", server.port))  # opened, but never used
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{server.port}/", timeout=5) as page:
                self.assertEqual(page.status, 200)
        finally:
            idle.close()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
