"""The automatic checks behind Section 8 of the report.

Run it with:  python tests.py

Each check starts from a freshly seeded database, so a run always sees the same
four stations, ten bicycles and four accounts. A check drives the real app
through Flask's test client: send the form, follow the redirect, read the page,
then read the row that was written.
"""

import contextlib
import io
import os
import shutil
import sys
import time
from datetime import datetime, timedelta

import app as web
import db
import seed

RIDER = "13900000000"
OTHER_RIDER = "13700000001"
ADMIN = "13800000000"
FEE = 2.00          # a 35 minute ride: two started half hours

SNAPSHOT = os.path.join(os.path.dirname(db.DB_PATH), ".seed_snapshot.db")


def build_snapshot():
    """Seed once, keep a copy, so each check can start from it in a millisecond."""
    with contextlib.redirect_stdout(io.StringIO()):
        seed.main()
    shutil.copyfile(db.DB_PATH, SNAPSHOT)


def fresh():
    """Put the seeded copy back and return a test client."""
    shutil.copyfile(SNAPSHOT, db.DB_PATH)
    return web.app.test_client()


def second_client():
    """A second browser on the same database, without reseeding it."""
    return web.app.test_client()


def sign_in(client, phone, password):
    return client.post("/login", data={"phone": phone, "password": password},
                       follow_redirects=True)


def rider_client():
    client = fresh()
    sign_in(client, RIDER, "123456")
    return client


def admin_client():
    client = fresh()
    sign_in(client, ADMIN, "admin123")
    return client


def page_text(response):
    return response.get_data(as_text=True)


def rental_of(phone):
    return db.query_one(
        "SELECT r.* FROM rentals r JOIN users u ON u.id = r.user_id"
        " WHERE u.phone = ? AND r.status = 'active'", (phone,))


def bike(code):
    return db.query_one("SELECT * FROM bikes WHERE code = ?", (code,))


def backdate(minutes):
    """Move the open rental's start back in time, so the clock has a known price."""
    start = (datetime.now() - timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")
    db.execute("UPDATE rentals SET start_time = ? WHERE status = 'active'", (start,))


# --- rider session and rental (14) -----------------------------------------

def check_login():
    client = fresh()
    page = page_text(sign_in(client, RIDER, "123456"))
    assert "Welcome back, Demo Rider" in page
    assert "North Gate" in page


def check_login_wrong_password():
    client = fresh()
    page = page_text(sign_in(client, RIDER, "wrong-one"))
    assert "Wrong phone number or password" in page
    # no session was kept: the home page sends the visitor back to the form
    assert "Please log in first" in page_text(client.get("/", follow_redirects=True))


def check_unlock_unknown_code():
    client = rider_client()
    before = db.query_one("SELECT COUNT(*) AS n FROM rentals")["n"]
    page = page_text(client.post("/unlock", data={"code": "EB-9999"}, follow_redirects=True))
    assert "No bicycle has the code EB-9999" in page
    assert db.query_one("SELECT COUNT(*) AS n FROM rentals")["n"] == before


def check_unlock_maintenance():
    client = rider_client()
    page = page_text(client.post("/unlock", data={"code": "EB-1007"}, follow_redirects=True))
    assert "EB-1007 is under maintenance" in page
    assert bike("EB-1007")["station_id"] == 3


def check_unlock_low_battery():
    client = rider_client()
    page = page_text(client.post("/unlock", data={"code": "EB-1008"}, follow_redirects=True))
    assert "Battery of EB-1008 is too low" in page
    assert rental_of(RIDER) is None


def check_unlock_bike_in_use():
    first = rider_client()
    first.post("/unlock", data={"code": "EB-1001"})
    second = second_client()
    sign_in(second, OTHER_RIDER, "123456")
    page = page_text(second.post("/unlock", data={"code": "EB-1001"}, follow_redirects=True))
    assert "EB-1001 is already being ridden" in page
    assert rental_of(OTHER_RIDER) is None


def check_unlock_second_ride():
    client = rider_client()
    client.post("/unlock", data={"code": "EB-1001"})
    page = page_text(client.post("/unlock", data={"code": "EB-1002"}, follow_redirects=True))
    assert "You already have a ride in progress" in page
    assert bike("EB-1002")["status"] == "available"


def check_unlock_without_prefix():
    client = rider_client()
    page = page_text(client.post("/unlock", data={"code": "1002"}, follow_redirects=True))
    assert "Bicycle EB-1002 unlocked" in page

    # the same rows a typed code with the prefix would write
    rental = rental_of(RIDER)
    assert rental is not None and rental["start_station_id"] == 1
    used = bike("EB-1002")
    assert used["id"] == rental["bike_id"]
    assert used["status"] == "in_use" and used["station_id"] is None


def check_ride_page():
    client = rider_client()
    client.post("/unlock", data={"code": "EB-1004"})
    backdate(12)
    page = page_text(client.get("/ride"))
    assert "EB-1004" in page and "1.00" in page


def check_end_without_station():
    client = rider_client()
    client.post("/unlock", data={"code": "EB-1001"})
    page = page_text(client.post("/end-ride", data={}, follow_redirects=True))
    assert "Choose the station where you locked the bicycle" in page
    assert rental_of(RIDER) is not None


def check_end_ride_closes():
    client = rider_client()
    client.post("/unlock", data={"code": "EB-1001"})
    backdate(35)
    page = page_text(client.post("/end-ride", data={"station_id": 2}, follow_redirects=True))
    assert "Ride finished" in page

    closed = db.query_one("SELECT * FROM rentals ORDER BY id DESC LIMIT 1")
    assert closed["status"] == "completed" and closed["end_station_id"] == 2
    assert closed["minutes"] >= 35 and closed["fee"] == FEE

    # the same request puts the bicycle back on the dock, with less battery
    back = bike("EB-1001")
    assert back["status"] == "available" and back["station_id"] == 2
    assert back["battery"] == 96 - closed["minutes"]


def check_end_ride_takes_money():
    client = rider_client()
    client.post("/unlock", data={"code": "EB-1001"})
    backdate(35)
    client.post("/end-ride", data={"station_id": 2})
    balance = db.query_one("SELECT balance FROM users WHERE phone = ?", (RIDER,))["balance"]
    assert abs(balance - (50 - FEE)) < 0.001


def check_end_ride_short_balance():
    client = rider_client()
    client.post("/unlock", data={"code": "EB-1001"})
    backdate(35)
    db.execute("UPDATE users SET balance = 0.50 WHERE phone = ?", (RIDER,))

    page = page_text(client.post("/end-ride", data={"station_id": 2}, follow_redirects=True))
    assert "Your balance is 0.50 CNY but the ride costs 2.00 CNY" in page

    # nothing moved: the ride is still open, the bicycle is still out, no money taken
    assert rental_of(RIDER) is not None
    assert bike("EB-1001")["status"] == "in_use"
    balance = db.query_one("SELECT balance FROM users WHERE phone = ?", (RIDER,))["balance"]
    assert abs(balance - 0.50) < 0.001


def check_history_lists_ride():
    client = rider_client()
    client.post("/unlock", data={"code": "EB-1001"})
    backdate(35)
    client.post("/end-ride", data={"station_id": 2})
    page = page_text(client.get("/history"))
    assert "EB-1001" in page and "2.00" in page


def check_topup():
    client = rider_client()
    client.post("/topup", data={"amount": "10"})
    balance = db.query_one("SELECT balance FROM users WHERE phone = ?", (RIDER,))["balance"]
    assert abs(balance - 60) < 0.001
    page = page_text(client.post("/topup", data={"amount": "0"}, follow_redirects=True))
    assert "Enter an amount between 1 and 500" in page


# --- accounts and access (6) -----------------------------------------------

def check_register_duplicate_phone():
    client = fresh()
    before = db.query_one("SELECT COUNT(*) AS n FROM users")["n"]
    page = page_text(client.post("/register", data={
        "name": "Copy", "phone": RIDER, "password": "123456"}, follow_redirects=True))
    assert "already registered" in page
    assert db.query_one("SELECT COUNT(*) AS n FROM users")["n"] == before


def check_register_short_password():
    client = fresh()
    page = page_text(client.post("/register", data={
        "name": "Short", "phone": "13911110000", "password": "123"}, follow_redirects=True))
    assert "at least 6 characters" in page
    assert db.query_one("SELECT * FROM users WHERE phone = '13911110000'") is None


def check_register_new_account():
    client = fresh()
    page = page_text(client.post("/register", data={
        "name": "Nina Park", "phone": "13911112222", "password": "secret1"},
        follow_redirects=True))
    assert "Account created" in page
    user = db.query_one("SELECT * FROM users WHERE phone = '13911112222'")
    assert user["role"] == "user" and user["balance"] == 20


def check_new_account_login():
    client = fresh()
    client.post("/register", data={
        "name": "Nina Park", "phone": "13911112222", "password": "secret1"})
    page = page_text(sign_in(client, "13911112222", "secret1"))
    assert "Welcome back, Nina Park" in page


def check_rider_cannot_open_admin():
    client = rider_client()
    page = page_text(client.get("/admin", follow_redirects=True))
    assert "Administrator access only" in page
    assert "Revenue this week" not in page


def check_logout():
    client = rider_client()
    page = page_text(client.get("/logout", follow_redirects=True))
    assert "You have logged out" in page
    assert "Please log in first" in page_text(client.get("/", follow_redirects=True))


# --- administrator (8) ------------------------------------------------------

def check_admin_dashboard():
    client = admin_client()
    page = page_text(client.get("/admin"))
    assert "Revenue this week" in page and "Rides in progress" in page


def check_admin_add_station():
    client = admin_client()
    before = db.query_one("SELECT COUNT(*) AS n FROM stations")["n"]
    page = page_text(client.post("/admin/station/add", data={
        "name": "East Gate", "address": "East gate square", "capacity": "12"},
        follow_redirects=True))
    assert "Station added" in page
    assert db.query_one("SELECT COUNT(*) AS n FROM stations")["n"] == before + 1


def check_admin_station_needs_fields():
    client = admin_client()
    before = db.query_one("SELECT COUNT(*) AS n FROM stations")["n"]
    page = page_text(client.post("/admin/station/add", data={"name": "", "address": ""},
                                 follow_redirects=True))
    assert "both required" in page
    assert db.query_one("SELECT COUNT(*) AS n FROM stations")["n"] == before


def check_admin_add_bike():
    client = admin_client()
    page = page_text(client.post("/admin/bike/add", data={
        "code": "EB-2001", "station_id": "1", "battery": "80"}, follow_redirects=True))
    assert "Bicycle EB-2001 added" in page
    added = bike("EB-2001")
    assert added["status"] == "available" and added["station_id"] == 1


def check_admin_duplicate_code():
    client = admin_client()
    before = db.query_one("SELECT COUNT(*) AS n FROM bikes")["n"]
    page = page_text(client.post("/admin/bike/add", data={
        "code": "EB-1001", "station_id": "1", "battery": "90"}, follow_redirects=True))
    assert "already exists" in page
    assert db.query_one("SELECT COUNT(*) AS n FROM bikes")["n"] == before


def check_admin_change_status():
    client = admin_client()
    target = bike("EB-1002")["id"]
    page = page_text(client.post("/admin/bike/%d/status" % target,
                                 data={"status": "maintenance"}, follow_redirects=True))
    assert "is now maintenance" in page
    assert bike("EB-1002")["status"] == "maintenance"


def check_admin_move_bike():
    client = admin_client()
    target = bike("EB-1003")["id"]
    page = page_text(client.post("/admin/bike/%d/move" % target,
                                 data={"station_id": "4"}, follow_redirects=True))
    assert "moved" in page
    assert bike("EB-1003")["station_id"] == 4


def check_admin_in_use_bike_refused():
    rider_client().post("/unlock", data={"code": "EB-1001"})
    client = second_client()
    sign_in(client, ADMIN, "admin123")
    target = bike("EB-1001")["id"]
    page = page_text(client.post("/admin/bike/%d/status" % target,
                                 data={"status": "maintenance"}, follow_redirects=True))
    assert "being ridden cannot be changed" in page
    assert bike("EB-1001")["status"] == "in_use"


CHECKS = [
    ("login keeps the session", check_login),
    ("wrong password is refused", check_login_wrong_password),
    ("unknown code is refused", check_unlock_unknown_code),
    ("bicycle in maintenance is refused", check_unlock_maintenance),
    ("battery under 10 % is refused", check_unlock_low_battery),
    ("bicycle already ridden is refused", check_unlock_bike_in_use),
    ("a second ride is refused", check_unlock_second_ride),
    ("a code can be typed without its prefix", check_unlock_without_prefix),
    ("the ride page shows the running price", check_ride_page),
    ("ending without a station is refused", check_end_without_station),
    ("ending closes the rental and docks the bicycle", check_end_ride_closes),
    ("the fee leaves the balance", check_end_ride_takes_money),
    ("a short balance stops the payment", check_end_ride_short_balance),
    ("history lists the finished ride", check_history_lists_ride),
    ("top-up raises the balance and refuses a bad amount", check_topup),
    ("a used phone number is refused", check_register_duplicate_phone),
    ("a short password is refused", check_register_short_password),
    ("a new account is created", check_register_new_account),
    ("the new account can log in", check_new_account_login),
    ("a rider is sent away from the dashboard", check_rider_cannot_open_admin),
    ("logout clears the session", check_logout),
    ("the dashboard loads", check_admin_dashboard),
    ("a station is added", check_admin_add_station),
    ("a station needs a name and an address", check_admin_station_needs_fields),
    ("a bicycle is added", check_admin_add_bike),
    ("a duplicate code is refused", check_admin_duplicate_code),
    ("a status is changed", check_admin_change_status),
    ("a bicycle is moved", check_admin_move_bike),
    ("a bicycle in use cannot be changed", check_admin_in_use_bike_refused),
]


def main():
    passed, failed = 0, []
    build_snapshot()
    started = time.time()

    for name, check in CHECKS:
        try:
            check()
            passed += 1
            print("  ok    %s" % name)
        except AssertionError as error:
            failed.append(name)
            print("  FAIL  %s" % name)
            print("        %s" % error)

    seconds = time.time() - started
    fresh()                      # leave the working database in its seeded state
    if os.path.exists(SNAPSHOT):
        os.remove(SNAPSHOT)
    print("\n%d passed, %d failed, %.1f seconds" % (passed, len(failed), seconds))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
