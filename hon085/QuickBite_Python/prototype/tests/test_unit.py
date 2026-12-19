"""Unit tests: each one checks a single rule in pricing.py, payment.py or order_status.py.

Run all tests with:  python -m unittest discover -s tests -v
"""
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import order_status  # noqa: E402
import payment  # noqa: E402
from pricing import OrderError, price_line, quote  # noqa: E402
from tests.helpers import fresh_db, item_id, option_id  # noqa: E402

BURGER = "Firecracker Spicy Burger"


class PricingTests(unittest.TestCase):
    def setUp(self):
        self.db = fresh_db()
        self.burger = item_id(self.db, BURGER)
        self.mild = option_id(self.db, BURGER, "Mild")

    def burger_line(self, *extra_options, quantity=1):
        return {"item_id": self.burger, "quantity": quantity,
                "option_ids": [self.mild] + [option_id(self.db, BURGER, o) for o in extra_options]}

    def test_ut01_unit_price_adds_each_chosen_option(self):
        """UT-01 unit price adds the price of each chosen option"""
        line = price_line(self.db, self.burger_line("Cheese slice", "Bacon", quantity=2))
        self.assertEqual(line["unit_price"], 2100 + 300 + 500)
        self.assertEqual(line["line_total"], 2900 * 2)

    def test_ut02_required_group_needs_a_choice(self):
        """UT-02 a required option group must have a choice"""
        with self.assertRaisesRegex(OrderError, "spice level"):
            price_line(self.db, {"item_id": self.burger, "quantity": 1, "option_ids": []})

    def test_ut03_group_maximum_is_enforced(self):
        """UT-03 a group cannot have more choices than its maximum"""
        hot = option_id(self.db, BURGER, "Extra hot")
        with self.assertRaisesRegex(OrderError, "at most 1"):
            price_line(self.db, {"item_id": self.burger, "quantity": 1, "option_ids": [self.mild, hot]})

    def test_ut04_options_from_another_item_are_rejected(self):
        """UT-04 options from another item are rejected"""
        large_fries = option_id(self.db, "Fries", "Large")
        with self.assertRaisesRegex(OrderError, "do not belong"):
            price_line(self.db, {"item_id": self.burger, "quantity": 1, "option_ids": [self.mild, large_fries]})

    def test_ut05_quantity_must_be_1_to_20(self):
        """UT-05 quantity must be between 1 and 20"""
        for bad in (0, 21, None):
            with self.assertRaises(OrderError):
                price_line(self.db, self.burger_line(quantity=bad))
        self.assertEqual(price_line(self.db, self.burger_line(quantity=20))["quantity"], 20)

    def test_ut06_sold_out_items_cannot_be_ordered(self):
        """UT-06 sold-out items cannot be ordered"""
        self.db.execute("UPDATE menu_items SET is_available = 0 WHERE id = ?", (self.burger,))
        with self.assertRaises(OrderError) as caught:
            price_line(self.db, self.burger_line())
        self.assertEqual(caught.exception.status, 409)

    def test_ut07_delivery_fee_and_minimum(self):
        """UT-07 delivery adds a ¥6 fee and needs a ¥30 minimum"""
        with self.assertRaisesRegex(OrderError, "minimum"):
            quote(self.db, [self.burger_line()], "DELIVERY")
        bill = quote(self.db, [self.burger_line(quantity=2)], "DELIVERY")
        self.assertEqual(bill["delivery_fee"], 600)
        self.assertEqual(bill["total"], 4200 + 600)
        self.assertEqual(quote(self.db, [self.burger_line()], "PICKUP")["delivery_fee"], 0)

    def test_ut08_student_promo_is_capped(self):
        """UT-08 promo code STUDENT10 gives 10% off, capped at ¥20"""
        small = quote(self.db, [self.burger_line(quantity=2)], "PICKUP", "student10")
        self.assertEqual(small["discount"], 420)
        big = quote(self.db, [self.burger_line(quantity=20)], "PICKUP", "STUDENT10")
        self.assertEqual(big["discount"], 2000)
        with self.assertRaisesRegex(OrderError, "not valid"):
            quote(self.db, [self.burger_line()], "PICKUP", "FREEFOOD")

    def test_ut09_empty_cart_and_missing_fulfilment(self):
        """UT-09 empty cart and missing fulfilment are rejected"""
        with self.assertRaisesRegex(OrderError, "empty"):
            quote(self.db, [], "PICKUP")
        with self.assertRaisesRegex(OrderError, "pickup or delivery"):
            quote(self.db, [self.burger_line()], None)


class PaymentTests(unittest.TestCase):
    TODAY = date(2026, 12, 15)

    def test_ut10_luhn_check(self):
        """UT-10 Luhn check accepts valid and rejects invalid card numbers"""
        self.assertTrue(payment.luhn_valid("4242424242424242"))
        self.assertTrue(payment.luhn_valid("4000000000000002"))
        self.assertFalse(payment.luhn_valid("4242424242424241"))

    def test_ut11_gateway_results(self):
        """UT-11 simulated gateway: approve, decline, and validation errors"""
        ok = payment.charge("CARD", 2100, "4242 4242 4242 4242", "12/28", "123", self.TODAY)
        self.assertTrue(ok["approved"])
        self.assertEqual(ok["label"], "Credit card ending 4242")
        self.assertTrue(ok["reference"].startswith("SIM-CARD-"))
        declined = payment.charge("CARD", 2100, "4000000000000002", "12/28", "123", self.TODAY)
        self.assertFalse(declined["approved"])
        self.assertIn("declined", declined["reason"])
        self.assertFalse(payment.charge("CARD", 2100, "1234", "12/28", "123", self.TODAY)["approved"])
        self.assertFalse(payment.charge("CARD", 2100, "4242424242424242", "11/26", "123", self.TODAY)["approved"])
        self.assertTrue(payment.charge("CARD", 2100, "4242424242424242", "12/26", "123", self.TODAY)["approved"])
        self.assertFalse(payment.charge("CARD", 2100, "4242424242424242", "12/28", "12", self.TODAY)["approved"])
        self.assertFalse(payment.charge("BITCOIN", 2100)["approved"])
        self.assertFalse(payment.charge("CARD", 0)["approved"])

    def test_ut13_wallets_follow_the_phone(self):
        """UT-13 WeChat Pay and Alipay are approved only when confirmed on the phone"""
        for method, label in (("WECHAT", "WeChat Pay"), ("ALIPAY", "Alipay")):
            paid = payment.charge(method, 2100, confirmed=True)
            self.assertTrue(paid["approved"] and paid["paid"])
            self.assertEqual(paid["label"], label)
            self.assertTrue(paid["reference"].startswith(f"SIM-{method}-"))
            refused = payment.charge(method, 2100)
            self.assertFalse(refused["approved"])
            self.assertIn("cancelled on the phone", refused["reason"])

    def test_ut14_cash_is_accepted_but_not_paid_yet(self):
        """UT-14 cash is accepted, but the money is still to be collected"""
        result = payment.charge("CASH", 2100)
        self.assertTrue(result["approved"])
        self.assertFalse(result["paid"])


class StatusTests(unittest.TestCase):
    def test_ut12_status_life_cycle(self):
        """UT-12 order status follows the allowed life cycle"""
        can = order_status.can_change
        self.assertTrue(can("PICKUP", "RECEIVED", "PREPARING"))
        self.assertTrue(can("PICKUP", "READY", "COMPLETED"))
        self.assertFalse(can("PICKUP", "RECEIVED", "COMPLETED"))
        self.assertFalse(can("PICKUP", "PREPARING", "CANCELLED"))
        self.assertFalse(can("PICKUP", "READY", "OUT_FOR_DELIVERY"))
        self.assertTrue(can("DELIVERY", "READY", "OUT_FOR_DELIVERY"))
        self.assertFalse(can("DELIVERY", "READY", "COMPLETED"))
        self.assertEqual(order_status.next_statuses("PICKUP", "COMPLETED"), [])


if __name__ == "__main__":
    unittest.main()
