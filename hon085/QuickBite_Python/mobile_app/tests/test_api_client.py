"""Tests of the connection between the mobile app and a real, running server (MT-01 to MT-06).

No window is opened, so these tests also run on a computer without a screen.
Run from the mobile_app folder:  python -m unittest tests.test_api_client -v
"""
import sys
import tempfile
import threading
import unittest
from pathlib import Path

MOBILE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MOBILE))
sys.path.insert(1, str(MOBILE.parent / "prototype"))

from werkzeug.serving import WSGIRequestHandler, make_server  # noqa: E402

import orders  # noqa: E402
from api_client import ApiClient, ApiError  # noqa: E402
from app import create_app  # noqa: E402

PHONE = "13800138000"


class QuietHandler(WSGIRequestHandler):
    def log(self, *args):
        """Keep the test output clean."""


class ApiClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.web = create_app(str(Path(tempfile.mkdtemp()) / "test.db"))
        cls.server = make_server("127.0.0.1", 0, cls.web, threaded=True, request_handler=QuietHandler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.api = ApiClient(f"http://127.0.0.1:{cls.server.port}/")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def place(self):
        """Order the first menu item with its first required options."""
        item = self.api.menu()["categories"][0]["items"][0]
        options = [group["options"][0]["id"] for group in item["groups"] if group["min_select"]]
        cart = [{"item_id": item["id"], "quantity": 1, "option_ids": options}]
        return self.api.place_order(cart, {"name": "Wang Fang", "phone": PHONE, "fulfilment": "PICKUP"})

    def test_mt01_menu_has_categories_and_four_payment_methods(self):
        """MT-01 the app receives the menu and the four payment methods"""
        menu = self.api.menu()
        self.assertEqual(sum(len(c["items"]) for c in menu["categories"]), 16)
        self.assertEqual(set(menu["payment_methods"]), {"WECHAT", "ALIPAY", "CARD", "CASH"})

    def test_mt02_order_and_pay_with_wechat(self):
        """MT-02 an order from the app is paid with WeChat Pay and reaches the kitchen"""
        number = self.place()["order_no"]
        self.assertTrue(self.api.pay(number, PHONE, "WECHAT", confirmed=True)["approved"])
        order = self.api.track(number, PHONE)
        self.assertEqual((order["status"], order["payment_status"]), ("RECEIVED", "PAID"))

    def test_mt03_declined_card_can_be_retried_in_cash(self):
        """MT-03 after a declined card the customer can still choose cash"""
        number = self.place()["order_no"]
        first = self.api.pay(number, PHONE, "CARD", card_number="4000000000000002", expiry="12/30", cvv="123")
        self.assertEqual((first["approved"], first["attempts_left"]), (False, 2))
        self.assertTrue(self.api.pay(number, PHONE, "CASH")["approved"])
        self.assertEqual(self.api.track(number, PHONE)["payment_status"], "DUE")

    def test_mt04_status_change_and_cancel_rule(self):
        """MT-04 the app sees the new kitchen status and can no longer cancel"""
        number = self.place()["order_no"]
        self.api.pay(number, PHONE, "ALIPAY", confirmed=True)
        orders.update_status(self.web.db, number, "PREPARING", "staff")
        self.assertFalse(self.api.track(number, PHONE)["can_cancel"])
        with self.assertRaises(ApiError):
            self.api.cancel(number, PHONE)

    def test_mt05_wrong_phone_number_shows_nothing(self):
        """MT-05 an order cannot be opened with another phone number"""
        number = self.place()["order_no"]
        with self.assertRaises(ApiError):
            self.api.track(number, "13900000000")

    def test_mt06_no_server_gives_a_clear_message(self):
        """MT-06 without a server the customer gets a message, not a crash"""
        for address in ("http://127.0.0.1:9", "not an address"):
            with self.assertRaisesRegex(ApiError, "Cannot reach QuickBite"):
                ApiClient(address).menu()


if __name__ == "__main__":
    unittest.main()
