"""Test cases for the business rules. Run with:  python -m unittest discover -s tests -v"""
import os, sys, tempfile, unittest
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db, services
from services import ServiceError, StationController

class Base(unittest.TestCase):
    def setUp(self):
        self.path = tempfile.mktemp(suffix=".db")
        self.c = db.get_conn(self.path)
        db.init_db(self.c)
        self.ctrl = StationController()
        self.user = services.register_user(self.c, "Test User", "t@example.com", "", "secret1")
        self.user2 = services.register_user(self.c, "Other User", "o@example.com", "", "secret2")
        self.now = datetime(2026, 12, 14, 10, 0, 0)
    def tearDown(self):
        self.c.close(); os.remove(self.path)
    def rent(self, uid=None, qr="PB-0001", now=None):
        return services.rent_power_bank(self.c, uid or self.user, qr, now or self.now, self.ctrl)
    def ret(self, rid, station=1, minutes=45, uid=None):
        return services.return_power_bank(self.c, uid or self.user, rid, station, self.now + timedelta(minutes=minutes), self.ctrl)

class FeeTests(unittest.TestCase):   # TC-01 .. TC-07
    def test_15_minutes(self):   self.assertEqual(services.fee_for_minutes(15)["total"], 2.5)
    def test_45_minutes(self):   self.assertEqual(services.fee_for_minutes(45)["total"], 7.5)
    def test_exactly_20_min(self): self.assertEqual(services.fee_for_minutes(20)["total"], 2.5)
    def test_21_min_two_blocks(self): self.assertEqual(services.fee_for_minutes(21)["total"], 5.0)
    def test_daily_cap(self):    self.assertEqual(services.fee_for_minutes(180)["total"], 20.0)
    def test_26_hours(self):     self.assertEqual(services.fee_for_minutes(26 * 60)["total"], 45.0)
    def test_lost_80_hours(self):
        f = services.fee_for_minutes(80 * 60)
        self.assertEqual((f["base"], f["penalty"], f["compensation"], f["total"]), (80.0, 10.0, 99.0, 189.0))

class AccountTests(Base):            # TC-08 .. TC-11
    def test_duplicate_email(self):
        with self.assertRaises(ServiceError): services.register_user(self.c, "X", "t@example.com", "", "secret1")
    def test_short_password(self):
        with self.assertRaises(ServiceError): services.register_user(self.c, "X", "x@example.com", "", "123")
    def test_password_is_hashed(self):
        h = self.c.execute("SELECT password_hash FROM users WHERE user_id=?", (self.user,)).fetchone()[0]
        self.assertNotEqual(h, "secret1")
    def test_login(self):
        self.assertEqual(services.authenticate(self.c, "t@example.com", "secret1")["user_id"], self.user)
        with self.assertRaises(ServiceError): services.authenticate(self.c, "t@example.com", "wrong")

class RentTests(Base):               # TC-12 .. TC-18
    def test_rent_success(self):
        rid = self.rent()
        b = self.c.execute("SELECT status, station_id FROM power_banks WHERE qr_code='PB-0001'").fetchone()
        self.assertEqual((b["status"], b["station_id"]), ("rented", None))
        self.assertEqual(self.c.execute("SELECT status FROM rentals WHERE rental_id=?", (rid,)).fetchone()[0], "active")
    def test_invalid_qr(self):
        with self.assertRaises(ServiceError): self.rent(qr="NOPE")
    def test_faulty_bank(self):
        with self.assertRaises(ServiceError): self.rent(qr="PB-0005")
    def test_second_active_rental_blocked(self):
        self.rent()
        with self.assertRaises(ServiceError): self.rent(qr="PB-0002")
    def test_same_bank_cannot_be_rented_twice(self):
        self.rent()
        with self.assertRaises(ServiceError): self.rent(uid=self.user2)
    def test_unlock_failure_changes_nothing(self):
        self.ctrl.fail_unlock = True
        with self.assertRaises(ServiceError): self.rent()
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM rentals").fetchone()[0], 0)
        self.assertEqual(self.c.execute("SELECT status FROM power_banks WHERE qr_code='PB-0001'").fetchone()[0], "available")
    def test_audit_log_written(self):
        rid = self.rent()
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM rental_audit_log WHERE rental_id=?", (rid,)).fetchone()[0], 1)

class ReturnPayTests(Base):          # TC-19 .. TC-25
    def test_return_and_pay(self):
        rid = self.rent(); self.ret(rid, station=2, minutes=45)
        r = self.c.execute("SELECT * FROM rentals WHERE rental_id=?", (rid,)).fetchone()
        self.assertEqual((r["status"], r["base_fee"]), ("payment_pending", 7.5))
        self.assertEqual(self.c.execute("SELECT station_id, status FROM power_banks WHERE qr_code='PB-0001'").fetchone()[0], 2)
        res = services.pay_rental(self.c, self.user, rid)
        self.assertTrue(res["approved"])
        self.assertEqual(self.c.execute("SELECT status FROM rentals WHERE rental_id=?", (rid,)).fetchone()[0], "completed")
    def test_declined_payment_blocks_new_rental(self):
        rid = self.rent(); self.ret(rid)
        self.assertFalse(services.pay_rental(self.c, self.user, rid, decline=True)["approved"])
        with self.assertRaises(ServiceError): self.rent(qr="PB-0002", now=self.now + timedelta(hours=2))
        self.assertGreater(self.c.execute("SELECT unpaid_balance FROM users WHERE user_id=?", (self.user,)).fetchone()[0], 0)
    def test_retry_payment_then_rent_again(self):
        rid = self.rent(); self.ret(rid)
        services.pay_rental(self.c, self.user, rid, decline=True)
        self.assertTrue(services.pay_rental(self.c, self.user, rid)["approved"])
        self.rent(qr="PB-0002", now=self.now + timedelta(hours=2))
    def test_no_free_slot(self):
        self.c.execute("UPDATE stations SET total_slots=1 WHERE station_id=2")   # station 2 already holds 2 banks
        rid = self.rent()
        with self.assertRaises(ServiceError): self.ret(rid, station=2)
        self.assertEqual(self.c.execute("SELECT status FROM rentals WHERE rental_id=?", (rid,)).fetchone()[0], "active")
    def test_return_detection_failure(self):
        rid = self.rent(); self.ctrl.fail_open = True
        with self.assertRaises(ServiceError): self.ret(rid)
        self.assertEqual(self.c.execute("SELECT status FROM rentals WHERE rental_id=?", (rid,)).fetchone()[0], "active")
    def test_cannot_return_other_users_rental(self):
        rid = self.rent()
        with self.assertRaises(ServiceError): self.ret(rid, uid=self.user2)
    def test_cannot_pay_twice(self):
        rid = self.rent(); self.ret(rid); services.pay_rental(self.c, self.user, rid)
        with self.assertRaises(ServiceError): services.pay_rental(self.c, self.user, rid)

class OverdueTests(Base):            # TC-26 .. TC-30
    def test_not_overdue_before_24h(self):
        self.rent()
        self.assertEqual(services.run_overdue_check(self.c, self.now + timedelta(hours=23))["flagged"], 0)
    def test_flagged_after_24h_penalty_once(self):
        rid = self.rent()
        services.run_overdue_check(self.c, self.now + timedelta(hours=25))
        services.run_overdue_check(self.c, self.now + timedelta(hours=26))
        r = self.c.execute("SELECT * FROM rentals WHERE rental_id=?", (rid,)).fetchone()
        self.assertEqual((r["status"], r["overdue_penalty"]), ("overdue", 10.0))
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM rental_audit_log WHERE new_status='overdue'").fetchone()[0], 1)
    def test_overdue_return_adds_penalty(self):
        rid = self.rent(); services.run_overdue_check(self.c, self.now + timedelta(hours=26))
        self.ret(rid, minutes=26 * 60)
        r = self.c.execute("SELECT * FROM rentals WHERE rental_id=?", (rid,)).fetchone()
        self.assertEqual(services.rental_total(r), 45.0)
    def test_lost_after_72h(self):
        rid = self.rent(); res = services.run_overdue_check(self.c, self.now + timedelta(hours=73))
        self.assertEqual(res["lost"], 1)
        self.assertEqual(self.c.execute("SELECT status FROM power_banks WHERE qr_code='PB-0001'").fetchone()[0], "lost")
        self.assertEqual(self.c.execute("SELECT compensation_fee FROM rentals WHERE rental_id=?", (rid,)).fetchone()[0], 99.0)
    def test_admin_close_and_mark_lost(self):
        rid = self.rent(); services.run_overdue_check(self.c, self.now + timedelta(hours=30))
        services.admin_close_rental(self.c, rid, 1, self.now + timedelta(hours=30))
        self.assertEqual(self.c.execute("SELECT status FROM rentals WHERE rental_id=?", (rid,)).fetchone()[0], "payment_pending")
        rid2 = self.rent(uid=self.user2, qr="PB-0003", now=self.now + timedelta(hours=31))
        services.admin_mark_lost(self.c, rid2, 1, self.now + timedelta(hours=33))
        self.assertEqual(self.c.execute("SELECT compensation_fee FROM rentals WHERE rental_id=?", (rid2,)).fetchone()[0], 99.0)

class AdminTests(Base):              # TC-31 .. TC-35
    def test_add_station_validation(self):
        with self.assertRaises(ServiceError): services.add_station(self.c, "", "Area", 5)
        with self.assertRaises(ServiceError): services.add_station(self.c, "S", "Area", "abc")
        services.add_station(self.c, "New", "North", 4)
    def test_deactivated_station_hidden_from_users(self):
        services.toggle_station(self.c, 1)
        self.assertNotIn("Library Station", [s["name"] for s in services.list_stations(self.c)])
    def test_search_stations(self):
        self.assertEqual([s["name"] for s in services.list_stations(self.c, "metro")], ["Metro Exit A"])
    def test_faulty_bank_cannot_be_rented(self):
        services.set_bank_status(self.c, 1, "faulty")
        with self.assertRaises(ServiceError): self.rent()
    def test_sql_injection_text_is_harmless(self):
        self.assertEqual(len(services.list_stations(self.c, "x' OR '1'='1")), 0)

if __name__ == "__main__":
    unittest.main()
