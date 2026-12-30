"""Driver matching and the 20-second offer timeout (FR-06, FR-14, FR-15, BR-02, BR-03, BR-04).

How the timeout works WITHOUT background threads (risk R-07):
every offer row stores `offered_at`. Whenever a page that shows rides or offers
is loaded, expire_offers() looks for PENDING offers older than 20 seconds,
marks them TIMEOUT, and offers the ride to the next nearest driver."""
from app.config import Config
from app.db import transaction, fetch_all, fetch_one
from app.services.map_service import get_distance
from app.services.ride_state import change_state, NOW


class OfferError(Exception):
    """The offer cannot be accepted or rejected (expired, taken, wrong driver ...)."""


def find_candidates(cur, ride_id, pickup_lat, pickup_lng):
    """Drivers who are ONLINE_AVAILABLE, approved, active, within 5 km (BR-02),
    not yet offered this ride, and not holding another pending offer.
    Returned nearest first."""
    cur.execute(
        "SELECT d.user_id, d.current_lat, d.current_lng "
        "FROM drivers d JOIN users u ON u.id = d.user_id "
        "WHERE d.driver_status = 'ONLINE_AVAILABLE' AND d.approval_status = 'APPROVED' "
        "  AND u.account_status = 'ACTIVE' AND d.current_lat IS NOT NULL "
        "  AND d.user_id NOT IN (SELECT driver_id FROM ride_offers WHERE ride_id = %s) "
        "  AND d.user_id NOT IN (SELECT o.driver_id FROM ride_offers o "
        "                        JOIN rides r ON r.id = o.ride_id "
        "                        WHERE o.response = 'PENDING' AND r.status = 'REQUESTED')",
        (ride_id,))
    found = []
    for d in cur.fetchall():
        km = get_distance(pickup_lat, pickup_lng, d["current_lat"], d["current_lng"])
        if km <= Config.MATCH_RADIUS_KM:
            found.append((km, d["user_id"]))
    found.sort()                      # nearest first, ties by driver id
    return found


def offer_next_driver(cur, ride_id):
    """Offer the ride to the next nearest driver, or cancel it (AD-01 loop).
    Must run inside a transaction. Returns 'OFFERED', 'CANCELLED' or 'SKIPPED'."""
    cur.execute("SELECT status, offers_made, pickup_lat, pickup_lng "
                "FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
    ride = cur.fetchone()
    if ride is None or ride["status"] != "REQUESTED":
        return "SKIPPED"

    candidates = []
    if ride["offers_made"] < Config.MAX_OFFERS:                    # BR-04
        candidates = find_candidates(cur, ride_id, ride["pickup_lat"], ride["pickup_lng"])

    if not candidates:
        change_state(cur, ride_id, "CANCELLED", cancel_reason="NO_DRIVER_AVAILABLE")
        return "CANCELLED"

    _, driver_id = candidates[0]
    cur.execute("INSERT INTO ride_offers (ride_id, driver_id) VALUES (%s, %s)",
                (ride_id, driver_id))
    cur.execute("UPDATE rides SET offers_made = offers_made + 1 WHERE id = %s", (ride_id,))
    return "OFFERED"


def expire_offers():
    """Time out offers older than 20 s and pass the ride on. Safe to call often."""
    expired = fetch_all(
        "SELECT DISTINCT o.ride_id FROM ride_offers o JOIN rides r ON r.id = o.ride_id "
        "WHERE o.response = 'PENDING' AND r.status = 'REQUESTED' "
        "  AND TIMESTAMPDIFF(SECOND, o.offered_at, NOW()) >= %s",
        (Config.OFFER_TIMEOUT_SECONDS,))
    for row in expired:
        with transaction() as cur:
            cur.execute("SELECT id FROM rides WHERE id = %s FOR UPDATE", (row["ride_id"],))
            cur.execute(
                "UPDATE ride_offers SET response = 'TIMEOUT' "
                "WHERE ride_id = %s AND response = 'PENDING' "
                "  AND TIMESTAMPDIFF(SECOND, offered_at, NOW()) >= %s",
                (row["ride_id"], Config.OFFER_TIMEOUT_SECONDS))
            if cur.rowcount > 0:
                offer_next_driver(cur, row["ride_id"])


def get_pending_offer(driver_id):
    """The offer this driver can answer right now, with ride details (FR-14)."""
    offer = fetch_one(
        "SELECT o.ride_id, r.pickup_name, r.pickup_lat, r.pickup_lng, r.dest_name, "
        "       r.estimated_fare, r.distance_km, "
        "       %s - TIMESTAMPDIFF(SECOND, o.offered_at, NOW()) AS seconds_left "
        "FROM ride_offers o JOIN rides r ON r.id = o.ride_id "
        "WHERE o.driver_id = %s AND o.response = 'PENDING' AND r.status = 'REQUESTED' "
        "  AND TIMESTAMPDIFF(SECOND, o.offered_at, NOW()) < %s "
        "ORDER BY o.offered_at DESC LIMIT 1",
        (Config.OFFER_TIMEOUT_SECONDS, driver_id, Config.OFFER_TIMEOUT_SECONDS))
    if offer:
        d = fetch_one("SELECT current_lat, current_lng FROM drivers WHERE user_id = %s",
                      (driver_id,))
        offer["km_to_pickup"] = get_distance(offer["pickup_lat"], offer["pickup_lng"],
                                             d["current_lat"], d["current_lng"])
    return offer


def accept_offer(driver_id, ride_id):
    """Driver accepts (UC-01 step 7, UC-02 steps 2-3).
    Ride goes REQUESTED -> MATCHED -> DRIVER_ARRIVING and the driver becomes ON_TRIP."""
    with transaction() as cur:
        cur.execute("SELECT status FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
        ride = cur.fetchone()
        cur.execute("SELECT id, response, TIMESTAMPDIFF(SECOND, offered_at, NOW()) AS age "
                    "FROM ride_offers WHERE ride_id = %s AND driver_id = %s FOR UPDATE",
                    (ride_id, driver_id))
        offer = cur.fetchone()
        if (ride is None or offer is None or ride["status"] != "REQUESTED"
                or offer["response"] != "PENDING"):
            raise OfferError("This request is no longer available.")
        if offer["age"] >= Config.OFFER_TIMEOUT_SECONDS:
            raise OfferError("This request has expired.")

        cur.execute("SELECT driver_status FROM drivers WHERE user_id = %s FOR UPDATE",
                    (driver_id,))
        if cur.fetchone()["driver_status"] != "ONLINE_AVAILABLE":
            raise OfferError("You must be online and available to accept a ride.")

        cur.execute("UPDATE ride_offers SET response = 'ACCEPTED' WHERE id = %s", (offer["id"],))
        change_state(cur, ride_id, "MATCHED", driver_id=driver_id, matched_at=NOW)
        change_state(cur, ride_id, "DRIVER_ARRIVING")
        cur.execute("UPDATE drivers SET driver_status = 'ON_TRIP' WHERE user_id = %s", (driver_id,))


def reject_offer(driver_id, ride_id):
    """Driver rejects: offer the ride to the next nearest driver (BR-03)."""
    with transaction() as cur:
        cur.execute("SELECT status FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
        ride = cur.fetchone()
        cur.execute("UPDATE ride_offers SET response = 'REJECTED' "
                    "WHERE ride_id = %s AND driver_id = %s AND response = 'PENDING'",
                    (ride_id, driver_id))
        if ride is None or cur.rowcount == 0:
            raise OfferError("This request is no longer available.")
        offer_next_driver(cur, ride_id)
