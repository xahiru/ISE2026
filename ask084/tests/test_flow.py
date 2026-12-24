"""Integration tests: the whole system against a real MySQL test database.
Each test starts from a fresh schema, so tests never affect each other."""
from decimal import Decimal
import pytest
from tests.conftest import (ADMIN, PASS1, PASS2, D1, D2, D3, D4, FAR, PENDING)


def offered_driver(env, ride_id):
    row = env.one("SELECT driver_id FROM ride_offers WHERE ride_id=%s AND response='PENDING'",
                  (ride_id,))
    return row["driver_id"] if row else None


def matched_ride(env, p, d, driver_phone=D1):
    """Helper: passenger books, the driver accepts. Returns the ride id."""
    env.set_online(driver_phone)
    env.book(p)
    rid = env.ride()["id"]
    env.post(d, f"/driver/offer/{rid}/accept")
    return rid


# ---------------- the demo story ----------------

def test_full_happy_path(env):
    p, d = env.login(PASS1), env.login(D1)
    env.set_online(D1)

    r = env.book(p)                                           # UC-01
    assert r.status_code == 302
    ride = env.ride()
    assert ride["status"] == "REQUESTED" and ride["offers_made"] == 1
    assert offered_driver(env, ride["id"]) == env.uid(D1)
    assert ride["estimated_fare"] == Decimal("64.81")         # 8 + 24.7 x 2.30
    assert b"New ride request" in d.get("/driver/").data

    env.post(d, f"/driver/offer/{ride['id']}/accept")         # UC-02 steps 1-3
    ride = env.ride()
    assert ride["status"] == "DRIVER_ARRIVING" and ride["driver_id"] == env.uid(D1)
    assert ride["matched_at"] is not None
    assert env.driver(D1)["driver_status"] == "ON_TRIP"
    assert b"Your driver" in p.get(f"/passenger/ride/{ride['id']}").data

    env.post(d, f"/driver/ride/{ride['id']}/start")           # steps 4-5
    assert env.ride()["status"] == "IN_PROGRESS"
    env.post(d, f"/driver/ride/{ride['id']}/complete")        # steps 6-7
    ride = env.ride()
    assert ride["status"] == "COMPLETED" and ride["final_fare"] == Decimal("64.81")
    assert env.driver(D1)["driver_status"] == "ONLINE_AVAILABLE"
    assert env.one("SELECT amount FROM driver_earnings")["amount"] == Decimal("51.85")

    env.post(p, f"/passenger/ride/{ride['id']}/pay")          # UC-04
    assert env.ride()["payment_status"] == "PAID"
    env.post(p, f"/passenger/ride/{ride['id']}/rate", {"stars": "5"})   # UC-08
    assert env.one("SELECT stars FROM ratings")["stars"] == 5

    assert b"51.85" in d.get("/driver/earnings").data         # UC-10
    assert b"Changshui" in p.get("/passenger/history").data   # UC-09
    log = [r["new_status"] for r in env.rows("SELECT new_status FROM ride_status_log ORDER BY id")]
    assert log == ["REQUESTED", "MATCHED", "DRIVER_ARRIVING", "IN_PROGRESS", "COMPLETED"]


# ---------------- matching ----------------

def test_nearest_driver_gets_the_offer_first(env):
    for phone, (lat, lng) in [(D1, (24.8886, 102.8606)), (D2, (24.8890, 102.8610)),
                              (D3, (24.9000, 102.8700))]:
        env.set_online(phone, lat, lng)
    env.book(env.login(PASS1))
    assert offered_driver(env, env.ride()["id"]) == env.uid(D1)    # D1 is 0 km away


def test_far_and_unapproved_drivers_are_ignored(env):
    env.set_online(FAR, 25.1019, 102.9292)       # about 24 km away
    env.set_online(PENDING)                      # right at the station but not approved
    env.book(env.login(PASS1))
    ride = env.ride()
    assert ride["status"] == "CANCELLED" and ride["cancel_reason"] == "NO_DRIVER_AVAILABLE"


def test_no_driver_online(env):
    p = env.login(PASS1)
    env.book(p)
    assert env.ride()["cancel_reason"] == "NO_DRIVER_AVAILABLE"
    assert b"No driver was available" in p.get(f"/passenger/ride/{env.ride()['id']}").data


def test_only_one_driver_sees_the_offer(env):
    env.set_online(D1)
    env.set_online(D2, 24.8890, 102.8610)
    env.book(env.login(PASS1))
    assert b"New ride request" in env.login(D1).get("/driver/").data
    assert b"New ride request" not in env.login(D2).get("/driver/").data


def test_reject_passes_to_next_and_stops_after_three_offers(env):
    for phone, (lat, lng) in [(D1, (24.8886, 102.8606)), (D2, (24.8890, 102.8610)),
                              (D3, (24.9000, 102.8700)), (D4, (24.9100, 102.8800))]:
        env.set_online(phone, lat, lng)
    env.book(env.login(PASS1))
    rid = env.ride()["id"]
    for phone in (D1, D2, D3):                                   # three rejections (BR-04)
        assert offered_driver(env, rid) == env.uid(phone)
        env.post(env.login(phone), f"/driver/offer/{rid}/reject")
    ride = env.ride()
    assert ride["status"] == "CANCELLED" and ride["cancel_reason"] == "NO_DRIVER_AVAILABLE"
    assert ride["offers_made"] == 3
    assert env.one("SELECT COUNT(*) n FROM ride_offers WHERE driver_id=%s",
                   (env.uid(D4),))["n"] == 0                     # the 4th driver was never asked


def test_timeout_after_20_seconds_moves_to_next_driver(env):
    env.set_online(D1)
    env.set_online(D2, 24.8890, 102.8610)
    p = env.login(PASS1)
    env.book(p)
    rid = env.ride()["id"]
    env.run("UPDATE ride_offers SET offered_at = NOW() - INTERVAL 25 SECOND")
    p.get(f"/passenger/ride/{rid}")                              # any page load applies the timeout
    offers = env.rows("SELECT driver_id, response FROM ride_offers ORDER BY id")
    assert offers[0]["response"] == "TIMEOUT"
    assert offers[1]["driver_id"] == env.uid(D2) and offers[1]["response"] == "PENDING"


def test_expired_offer_cannot_be_accepted(env):
    env.set_online(D1)
    env.book(env.login(PASS1))
    rid = env.ride()["id"]
    env.run("UPDATE ride_offers SET offered_at = NOW() - INTERVAL 25 SECOND")
    env.post(env.login(D1), f"/driver/offer/{rid}/accept")
    assert env.ride()["status"] != "MATCHED"


# ---------------- one active ride ----------------

def test_cannot_have_two_active_rides(env):
    env.set_online(D1)
    p = env.login(PASS1)
    env.book(p)
    env.book(p)
    assert env.one("SELECT COUNT(*) n FROM rides")["n"] == 1


def test_same_pickup_and_destination_rejected(env):
    p = env.login(PASS1)
    env.book(p, pickup="South Railway", dest="South Railway")
    assert env.one("SELECT COUNT(*) n FROM rides")["n"] == 0


# ---------------- cancellation ----------------

def test_cancel_while_requested_is_free_and_closes_offer(env):
    env.set_online(D1)
    p = env.login(PASS1)
    env.book(p)
    rid = env.ride()["id"]
    env.post(p, f"/passenger/ride/{rid}/cancel")
    ride = env.ride()
    assert ride["status"] == "CANCELLED" and ride["cancel_reason"] == "PASSENGER_CANCELLED"
    assert ride["cancellation_fee"] == Decimal("0.00")
    assert env.one("SELECT response FROM ride_offers")["response"] == "TIMEOUT"


def test_cancel_within_two_minutes_is_free(env):
    p, d = env.login(PASS1), env.login(D1)
    rid = matched_ride(env, p, d)
    env.run("UPDATE rides SET matched_at = NOW() - INTERVAL 100 SECOND")
    env.post(p, f"/passenger/ride/{rid}/cancel")
    ride = env.ride()
    assert ride["status"] == "CANCELLED" and ride["cancellation_fee"] == Decimal("0.00")
    assert env.driver(D1)["driver_status"] == "ONLINE_AVAILABLE"    # driver is freed


def test_cancel_after_two_minutes_asks_for_fee_then_charges_5(env):
    p, d = env.login(PASS1), env.login(D1)
    rid = matched_ride(env, p, d)
    env.run("UPDATE rides SET matched_at = NOW() - INTERVAL 180 SECOND")
    r = env.post(p, f"/passenger/ride/{rid}/cancel")                # no confirmation yet
    assert r.status_code == 200 and b"5.00" in r.data
    assert env.ride()["status"] == "DRIVER_ARRIVING"               # nothing changed (AD-02 A2: keep ride)
    env.post(p, f"/passenger/ride/{rid}/cancel", {"accept_fee": "1"})
    ride = env.ride()
    assert ride["status"] == "CANCELLED" and ride["cancellation_fee"] == Decimal("5.00")
    assert env.driver(D1)["driver_status"] == "ONLINE_AVAILABLE"


def test_cannot_cancel_ride_in_progress(env):
    p, d = env.login(PASS1), env.login(D1)
    rid = matched_ride(env, p, d)
    env.post(d, f"/driver/ride/{rid}/start")
    env.post(p, f"/passenger/ride/{rid}/cancel", {"accept_fee": "1"})
    assert env.ride()["status"] == "IN_PROGRESS"


def test_other_passenger_cannot_cancel_or_view(env):
    p1, p2, d = env.login(PASS1), env.login(PASS2), env.login(D1)
    rid = matched_ride(env, p1, d)
    env.post(p2, f"/passenger/ride/{rid}/cancel", {"accept_fee": "1"})
    assert env.ride()["status"] == "DRIVER_ARRIVING"
    assert p2.get(f"/passenger/ride/{rid}").status_code == 404


# ---------------- trip rules ----------------

def test_trip_state_rules(env):
    p, d, other = env.login(PASS1), env.login(D1), env.login(D2)
    rid = matched_ride(env, p, d)
    env.post(d, f"/driver/ride/{rid}/complete")             # cannot complete before start
    assert env.ride()["status"] == "DRIVER_ARRIVING"
    env.post(other, f"/driver/ride/{rid}/start")            # not this driver's ride
    assert env.ride()["status"] == "DRIVER_ARRIVING"
    env.post(d, f"/driver/ride/{rid}/start")
    env.post(d, f"/driver/ride/{rid}/start")                # second start is refused
    assert env.ride()["status"] == "IN_PROGRESS"
    assert env.one("SELECT COUNT(*) n FROM ride_status_log WHERE new_status='IN_PROGRESS'")["n"] == 1


def test_failed_save_on_complete_rolls_everything_back(env, monkeypatch):
    p, d = env.login(PASS1), env.login(D1)
    rid = matched_ride(env, p, d)
    env.post(d, f"/driver/ride/{rid}/start")

    def boom(fare):
        raise RuntimeError("simulated database failure")
    monkeypatch.setattr("app.services.ride_service.driver_share", boom)
    env.post(d, f"/driver/ride/{rid}/complete")             # SD-02 [save fails]
    assert env.ride()["status"] == "IN_PROGRESS" and env.ride()["final_fare"] is None
    assert env.driver(D1)["driver_status"] == "ON_TRIP"
    assert env.one("SELECT COUNT(*) n FROM driver_earnings")["n"] == 0
    monkeypatch.undo()
    env.post(d, f"/driver/ride/{rid}/complete")             # retry works
    assert env.ride()["status"] == "COMPLETED"


def test_driver_cannot_go_offline_during_trip(env):
    p, d = env.login(PASS1), env.login(D1)
    matched_ride(env, p, d)
    env.post(d, "/driver/offline")
    assert env.driver(D1)["driver_status"] == "ON_TRIP"


# ---------------- payment ----------------

def completed_ride(env):
    p, d = env.login(PASS1), env.login(D1)
    rid = matched_ride(env, p, d)
    env.post(d, f"/driver/ride/{rid}/start")
    env.post(d, f"/driver/ride/{rid}/complete")
    return p, rid


def test_pay_twice_charges_once(env):
    p, rid = completed_ride(env)
    env.post(p, f"/passenger/ride/{rid}/pay")
    env.post(p, f"/passenger/ride/{rid}/pay")               # double click
    assert env.one("SELECT COUNT(*) n FROM payments")["n"] == 1


def test_failed_payment_can_retry_then_succeed(env):
    p, rid = completed_ride(env)
    env.post(p, f"/passenger/ride/{rid}/pay", {"simulate": "decline"})
    assert env.ride()["payment_status"] == "UNPAID"
    env.post(p, f"/passenger/ride/{rid}/pay")
    assert env.ride()["payment_status"] == "PAID"
    attempts = [r["result"] for r in env.rows("SELECT result FROM payments ORDER BY attempt_no")]
    assert attempts == ["FAILED", "SUCCESS"]


def test_three_failures_block_new_rides_until_admin_settles(env):
    p, rid = completed_ride(env)
    for _ in range(3):
        env.post(p, f"/passenger/ride/{rid}/pay", {"simulate": "decline"})
    assert env.ride()["payment_status"] == "PAYMENT_FAILED"
    env.post(p, f"/passenger/ride/{rid}/pay")               # 4th attempt is refused
    assert env.one("SELECT COUNT(*) n FROM payments")["n"] == 3
    env.set_online(D1)
    env.book(p)                                              # blocked
    assert env.one("SELECT COUNT(*) n FROM rides")["n"] == 1

    a = env.login(ADMIN)
    assert b"Mark settled" in a.get("/admin/trips").data
    env.post(a, f"/admin/rides/{rid}/settle")
    assert env.ride(rid)["payment_status"] == "PAID"
    env.book(p)
    assert env.one("SELECT COUNT(*) n FROM rides")["n"] == 2


def test_rating_rules(env):
    p, rid = completed_ride(env)
    env.post(p, f"/passenger/ride/{rid}/rate", {"stars": "4"})     # not paid yet
    assert env.one("SELECT COUNT(*) n FROM ratings")["n"] == 0
    env.post(p, f"/passenger/ride/{rid}/pay")
    env.post(p, f"/passenger/ride/{rid}/rate", {"stars": "9"})     # out of range
    assert env.one("SELECT COUNT(*) n FROM ratings")["n"] == 0
    env.post(p, f"/passenger/ride/{rid}/rate", {"stars": "4"})
    env.post(p, f"/passenger/ride/{rid}/rate", {"stars": "2"})     # second rating refused
    assert env.rows("SELECT stars FROM ratings") == [{"stars": 4}]


# ---------------- admin ----------------

def test_driver_approval_controls_going_online(env):
    pend = env.login(PENDING)
    env.post(pend, "/driver/online", {"place_id": env.place_id("South Railway")})
    assert env.driver(PENDING)["driver_status"] == "OFFLINE"
    a = env.login(ADMIN)
    env.post(a, f"/admin/drivers/{env.uid(PENDING)}/approval", {"decision": "APPROVED"})
    env.post(pend, "/driver/online", {"place_id": env.place_id("South Railway")})
    assert env.driver(PENDING)["driver_status"] == "ONLINE_AVAILABLE"


def test_suspended_user_is_logged_out_and_cannot_log_in(env):
    p, a = env.login(PASS1), env.login(ADMIN)
    env.post(a, f"/admin/users/{env.uid(PASS1)}/status", {"status": "SUSPENDED"})
    assert p.get("/passenger/").status_code == 302                  # sent to login
    client = env.app.test_client()
    r = env.post(client, "/login", {"phone": PASS1, "password": "Test@2026"})
    assert r.status_code == 200 and b"suspended" in r.data
    env.post(a, f"/admin/users/{env.uid(PASS1)}/status", {"status": "ACTIVE"})
    assert env.login(PASS1).get("/passenger/").status_code == 200


def test_cannot_suspend_user_with_active_ride(env):
    p = env.login(PASS1)
    env.set_online(D1)
    env.book(p)
    env.post(env.login(ADMIN), f"/admin/users/{env.uid(PASS1)}/status", {"status": "SUSPENDED"})
    assert env.one("SELECT account_status FROM users WHERE phone=%s", (PASS1,))["account_status"] == "ACTIVE"


def test_fare_change_applies_only_to_new_rides(env):
    env.set_online(D1)
    p, a = env.login(PASS1), env.login(ADMIN)
    env.book(p)
    first = env.ride()
    env.post(p, f"/passenger/ride/{first['id']}/cancel")
    env.post(a, "/admin/fares", {"base_fee": "10.00", "rate_per_km": "2.50"})
    env.book(p)
    second = env.ride()
    assert first["id"] != second["id"]
    assert env.ride(first["id"])["rate_used"] == Decimal("2.30")     # old ride unchanged
    assert second["rate_used"] == Decimal("2.50") and second["base_fee_used"] == Decimal("10.00")
    assert second["estimated_fare"] == Decimal("71.75")              # 10 + 24.7 x 2.50 = 71.75


@pytest.mark.parametrize("base,rate", [("-1", "2.30"), ("8", "0"), ("abc", "2.3"), ("8", "999")])
def test_bad_fare_settings_rejected(env, base, rate):
    a = env.login(ADMIN)
    env.post(a, "/admin/fares", {"base_fee": base, "rate_per_km": rate})
    assert env.one("SELECT COUNT(*) n FROM fare_settings")["n"] == 1


def test_admin_trip_filter(env):
    p = env.login(PASS1)
    env.book(p)                                                      # no driver -> CANCELLED
    env.set_online(D1)
    env.book(p)                                                      # stays REQUESTED
    a = env.login(ADMIN)
    html = a.get("/admin/trips?status=CANCELLED").data
    assert b"<td>CANCELLED" in html and b"<td>REQUESTED" not in html      # table cells only


# ---------------- security ----------------

def test_roles_are_enforced(env):
    p, d, a = env.login(PASS1), env.login(D1), env.login(ADMIN)
    assert p.get("/admin/").status_code == 403
    assert p.get("/driver/").status_code == 403
    assert d.get("/passenger/").status_code == 403
    assert a.get("/passenger/estimate").status_code == 403
    assert env.app.test_client().get("/passenger/").status_code == 302


def test_post_without_csrf_token_is_rejected(env):
    p = env.login(PASS1)
    assert p.post("/passenger/ride/request", data={"pickup_id": 1, "dest_id": 2}).status_code == 400


def test_sql_injection_attempt_fails_safely(env):
    client = env.app.test_client()
    r = env.post(client, "/login", {"phone": "' OR '1'='1", "password": "x"})
    assert r.status_code == 200 and b"Invalid phone number or password" in r.data


def test_login_lock_after_five_failures(env):
    client = env.app.test_client()
    for _ in range(5):
        env.post(client, "/login", {"phone": PASS1, "password": "wrong-password"})
    r = env.post(client, "/login", {"phone": PASS1, "password": "Test@2026"})
    assert r.status_code == 200 and b"locked" in r.data.lower()


def test_registration_and_pages_render(env):
    client = env.app.test_client()
    env.post(client, "/register", {"role": "DRIVER", "name": "New Driver", "phone": "13800000000",
                                   "password": "longenough1", "plate": "YA-N0001", "model": "BYD"})
    assert env.one("SELECT approval_status FROM drivers d JOIN users u ON u.id=d.user_id "
                   "WHERE u.phone='13800000000'")["approval_status"] == "PENDING"
    for url in ("/login", "/register"):
        assert client.get(url).status_code == 200


# ---------------- every page renders ----------------

def test_every_page_renders_without_error(env):
    p, d, a = env.login(PASS1), env.login(D1), env.login(ADMIN)
    # estimate page with a result and the Confirm button
    r = env.post(p, "/passenger/estimate", {"pickup_id": env.place_id("South Railway"),
                                            "dest_id": env.place_id("Changshui")})
    assert r.status_code == 200 and b"64.81" in r.data and b"Confirm ride" in r.data
    for url in ("/passenger/", "/passenger/estimate", "/passenger/history"):
        assert p.get(url).status_code == 200
    # driver pages in every state
    assert d.get("/driver/").status_code == 200 and d.get("/driver/earnings").status_code == 200
    rid = matched_ride(env, p, d)
    assert b"Start trip" in d.get("/driver/").data
    page = p.get(f"/passenger/ride/{rid}").data
    assert b"Driver position (simulated)" in page and b'http-equiv="refresh"' in page   # FR-08
    for url in ("/admin/", "/admin/users", "/admin/users?q=Driver&role=DRIVER", "/admin/drivers",
                "/admin/trips", "/admin/trips?status=COMPLETED&date_from=2020-01-01", "/admin/fares"):
        assert a.get(url).status_code == 200, url
    assert b"Passenger One" in a.get("/admin/users?q=19900000001").data
    assert b"Passenger Two" not in a.get("/admin/users?q=19900000001").data
