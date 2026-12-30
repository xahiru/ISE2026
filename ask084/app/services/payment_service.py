"""Pay for a completed ride (UC-04, FR-10, BR-07, NFR-10)."""
from app.config import Config
from app.db import transaction, fetch_all
from app.services import payment_sim
from app.services.ride_service import RideError


def pay_ride(ride_id, passenger_id, force_decline=False):
    """Returns 'SUCCESS', 'FAILED' (retry allowed), 'BLOCKED' (3rd failure) or 'ALREADY_PAID'.
    The ride row is locked, so a double-click cannot charge twice."""
    with transaction() as cur:
        cur.execute("SELECT passenger_id, status, payment_status, final_fare "
                    "FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
        ride = cur.fetchone()
        if ride is None or ride["passenger_id"] != passenger_id:
            raise RideError("Ride not found.")
        if ride["status"] != "COMPLETED":
            raise RideError("You can only pay for a completed ride.")
        if ride["payment_status"] == "PAID":                           # no double charge
            return "ALREADY_PAID"
        if ride["payment_status"] == "PAYMENT_FAILED":
            raise RideError("Payment is blocked after 3 failed attempts. Please contact support.")

        cur.execute("SELECT COUNT(*) AS n FROM payments WHERE ride_id = %s", (ride_id,))
        attempt_no = cur.fetchone()["n"] + 1                           # UNIQUE(ride_id, attempt_no)
        result = payment_sim.charge(ride_id, ride["final_fare"], attempt_no, force_decline)
        cur.execute("INSERT INTO payments (ride_id, attempt_no, amount, result) "
                    "VALUES (%s,%s,%s,%s)", (ride_id, attempt_no, ride["final_fare"], result))

        if result == "SUCCESS":
            cur.execute("UPDATE rides SET payment_status = 'PAID' WHERE id = %s", (ride_id,))
            return "SUCCESS"
        if attempt_no >= Config.MAX_PAYMENT_ATTEMPTS:                  # BR-07
            cur.execute("UPDATE rides SET payment_status = 'PAYMENT_FAILED' WHERE id = %s",
                        (ride_id,))
            return "BLOCKED"
        return "FAILED"


def get_payments(ride_id):
    return fetch_all("SELECT attempt_no, amount, result, created_at FROM payments "
                     "WHERE ride_id = %s ORDER BY attempt_no", (ride_id,))
