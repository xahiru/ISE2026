"""Administrator features (FR-19 to FR-22)."""
from decimal import Decimal, InvalidOperation
from app.config import Config
from app.db import transaction, fetch_one, fetch_all
from app.services.ride_state import ACTIVE_STATES


class AdminError(Exception):
    """An admin action was refused. The message is safe to show."""


def list_users(query="", role=""):
    """FR-19: list and search accounts."""
    sql = ("SELECT u.id, u.role, u.name, u.phone, u.account_status, u.created_at, "
           "       d.approval_status, d.driver_status "
           "FROM users u LEFT JOIN drivers d ON d.user_id = u.id WHERE 1=1")
    params = []
    if query:
        sql += " AND (u.name LIKE %s OR u.phone LIKE %s)"
        params += [f"%{query}%", f"%{query}%"]
    if role in ("PASSENGER", "DRIVER", "ADMIN"):
        sql += " AND u.role = %s"
        params.append(role)
    sql += " ORDER BY u.id LIMIT 200"
    return fetch_all(sql, params)


def set_account_status(admin_id, user_id, new_status):
    """Suspend or reactivate an account (FR-19)."""
    if new_status not in ("ACTIVE", "SUSPENDED"):
        raise AdminError("Invalid status.")
    with transaction() as cur:
        cur.execute("SELECT id, role FROM users WHERE id = %s FOR UPDATE", (user_id,))
        user = cur.fetchone()
        if user is None:
            raise AdminError("User not found.")
        if user["role"] == "ADMIN":
            raise AdminError("Administrator accounts cannot be suspended here.")
        if new_status == "SUSPENDED":
            marks = ",".join(["%s"] * len(ACTIVE_STATES))
            cur.execute(f"SELECT COUNT(*) AS n FROM rides WHERE (passenger_id = %s OR driver_id = %s) "
                        f"AND status IN ({marks})", (user_id, user_id, *ACTIVE_STATES))
            if cur.fetchone()["n"] > 0:
                raise AdminError("This user has an active ride. Try again when it has finished.")
            if user["role"] == "DRIVER":
                cur.execute("UPDATE drivers SET driver_status = 'OFFLINE' WHERE user_id = %s", (user_id,))
        cur.execute("UPDATE users SET account_status = %s WHERE id = %s", (new_status, user_id))


def list_drivers():
    """FR-20: drivers with their approval status, pending first."""
    return fetch_all(
        "SELECT u.id, u.name, u.phone, u.account_status, d.vehicle_plate, d.vehicle_model, "
        "       d.approval_status, d.driver_status "
        "FROM users u JOIN drivers d ON d.user_id = u.id "
        "ORDER BY FIELD(d.approval_status,'PENDING','APPROVED','REJECTED'), u.id")


def set_approval(user_id, new_status):
    if new_status not in ("APPROVED", "REJECTED"):
        raise AdminError("Invalid decision.")
    with transaction() as cur:
        cur.execute("SELECT driver_status FROM drivers WHERE user_id = %s FOR UPDATE", (user_id,))
        d = cur.fetchone()
        if d is None:
            raise AdminError("Driver not found.")
        if new_status == "REJECTED" and d["driver_status"] == "ON_TRIP":
            raise AdminError("This driver is on a trip right now.")
        extra = ", driver_status = 'OFFLINE'" if new_status == "REJECTED" else ""
        cur.execute(f"UPDATE drivers SET approval_status = %s{extra} WHERE user_id = %s",
                    (new_status, user_id))


def list_trips(status="", date_from="", date_to=""):
    """FR-21: all trips, filter by status and date."""
    sql = ("SELECT r.id, r.requested_at, r.status, r.payment_status, r.pickup_name, r.dest_name, "
           "       r.estimated_fare, r.final_fare, r.cancellation_fee, r.cancel_reason, "
           "       p.name AS passenger_name, d.name AS driver_name "
           "FROM rides r JOIN users p ON p.id = r.passenger_id "
           "LEFT JOIN users d ON d.id = r.driver_id WHERE 1=1")
    params = []
    if status in ("REQUESTED", "MATCHED", "DRIVER_ARRIVING", "IN_PROGRESS", "COMPLETED", "CANCELLED"):
        sql += " AND r.status = %s"
        params.append(status)
    if date_from:
        sql += " AND DATE(r.requested_at) >= %s"
        params.append(date_from)
    if date_to:
        sql += " AND DATE(r.requested_at) <= %s"
        params.append(date_to)
    sql += " ORDER BY r.id DESC LIMIT 200"
    return fetch_all(sql, params)


def settle_payment(ride_id):
    """Admin marks a PAYMENT_FAILED ride as settled offline (UC-04 E2 follow-up)."""
    with transaction() as cur:
        cur.execute("SELECT payment_status FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
        ride = cur.fetchone()
        if ride is None or ride["payment_status"] != "PAYMENT_FAILED":
            raise AdminError("This ride has no failed payment to settle.")
        cur.execute("UPDATE rides SET payment_status = 'PAID' WHERE id = %s", (ride_id,))


def get_fare_history():
    return fetch_all("SELECT f.id, f.base_fee, f.rate_per_km, f.updated_at, u.name AS updated_by "
                     "FROM fare_settings f LEFT JOIN users u ON u.id = f.updated_by "
                     "ORDER BY f.id DESC LIMIT 10")


def update_fares(admin_id, base_fee, rate_per_km):
    """FR-22: add a new settings row. Old rides keep the numbers stored in the ride."""
    try:
        base = Decimal(str(base_fee).strip()).quantize(Decimal("0.01"))
        rate = Decimal(str(rate_per_km).strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise AdminError("Enter the fees as numbers, for example 8.00 and 2.30.")
    if base < 0 or base > Decimal(str(Config.MAX_BASE_FEE)):
        raise AdminError(f"Base fee must be between 0 and {Config.MAX_BASE_FEE:.2f}.")
    if rate <= 0 or rate > Decimal(str(Config.MAX_RATE_PER_KM)):
        raise AdminError(f"Rate per km must be above 0 and at most {Config.MAX_RATE_PER_KM:.2f}.")
    with transaction() as cur:
        cur.execute("INSERT INTO fare_settings (base_fee, rate_per_km, updated_by) "
                    "VALUES (%s,%s,%s)", (base, rate, admin_id))


def dashboard_numbers():
    return {
        "users": fetch_all("SELECT role, COUNT(*) AS n FROM users GROUP BY role"),
        "pending_drivers": fetch_one("SELECT COUNT(*) AS n FROM drivers WHERE approval_status='PENDING'")["n"],
        "failed_payments": fetch_one("SELECT COUNT(*) AS n FROM rides WHERE payment_status='PAYMENT_FAILED'")["n"],
        "rides_by_status": fetch_all("SELECT status, COUNT(*) AS n FROM rides GROUP BY status"),
    }
