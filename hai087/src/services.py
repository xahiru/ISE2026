"""Business logic layer. Every function takes a database connection, so it can be tested
without the web interface."""
import math
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import config
from db import transaction

FMT = "%Y-%m-%d %H:%M:%S"

class ServiceError(Exception):
    """A rule was broken. The message tells the user what happened and what to do next."""

class StationController:
    """Simulated station hardware (the Station Controller actor). Set the flags to simulate failures."""
    def __init__(self):
        self.fail_unlock = False
        self.fail_open = False
    def unlock(self, bank_id):
        return not self.fail_unlock
    def open_slot(self, station_id):
        return not self.fail_open

controller = StationController()

def fmt(dt):
    return dt.strftime(FMT)

def parse(s):
    return datetime.strptime(s, FMT)

# ---------------- fee rule ----------------
def fee_for_minutes(minutes):
    """Fee = ceil(minutes / 20) x 2.5 CNY, capped at 20 CNY per 24 h.
    Over 24 h: one-time penalty; over 72 h: lost-device compensation."""
    minutes = round(minutes, 6)
    days = int(minutes // 1440)
    rem = minutes - days * 1440
    blocks = math.ceil(rem / config.BLOCK_MINUTES)
    if days == 0:
        blocks = max(1, blocks)            # at least one block is charged
    base = days * config.DAILY_CAP + min(config.DAILY_CAP, blocks * config.RATE_PER_BLOCK)
    penalty = config.OVERDUE_PENALTY if minutes > config.OVERDUE_HOURS * 60 else 0.0
    comp = config.LOST_COMPENSATION if minutes > config.LOST_HOURS * 60 else 0.0
    return {"base": base, "penalty": penalty, "compensation": comp, "total": base + penalty + comp}

def rental_minutes(rental, now):
    end = parse(rental["end_time"]) if rental["end_time"] else now
    return max(0.0, (end - parse(rental["start_time"])).total_seconds() / 60)

def rental_total(r):
    return r["base_fee"] + r["overdue_penalty"] + r["compensation_fee"]

# ---------------- helpers ----------------
def log(conn, rental_id, old, new, by, note, now):
    conn.execute("INSERT INTO rental_audit_log (rental_id,old_status,new_status,changed_by,changed_at,note) VALUES (?,?,?,?,?,?)",
                 (rental_id, old, new, by, fmt(now), note))

def refresh_balance(conn, user_id):
    rows = conn.execute(
        """SELECT base_fee+overdue_penalty+compensation_fee AS total FROM rentals r
           WHERE user_id=? AND status IN ('payment_pending','lost')
             AND NOT EXISTS (SELECT 1 FROM payments p WHERE p.rental_id=r.rental_id AND p.status='approved')""",
        (user_id,)).fetchall()
    total = sum(r["total"] for r in rows)
    conn.execute("UPDATE users SET unpaid_balance=? WHERE user_id=?", (total, user_id))
    return total

def free_slots(conn, station_id):
    st = conn.execute("SELECT total_slots FROM stations WHERE station_id=?", (station_id,)).fetchone()
    used = conn.execute("SELECT COUNT(*) FROM power_banks WHERE station_id=?", (station_id,)).fetchone()[0]
    return st["total_slots"] - used

# ---------------- accounts (FR1-FR3) ----------------
def register_user(conn, name, email, phone, password):
    name, email = (name or "").strip(), (email or "").strip().lower()
    if not name or "@" not in email or "." not in email.split("@")[-1]:
        raise ServiceError("Please enter your name and a valid email address.")
    if len(password or "") < 6:
        raise ServiceError("Password must have at least 6 characters.")
    if conn.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
        raise ServiceError("This email is already registered. Please log in instead.")
    cur = conn.execute("INSERT INTO users (full_name,email,phone,password_hash,created_at) VALUES (?,?,?,?,?)",
                       (name, email, (phone or "").strip(), generate_password_hash(password), fmt(datetime.now())))
    return cur.lastrowid

def authenticate(conn, email, password):
    u = conn.execute("SELECT * FROM users WHERE email=?", ((email or "").strip().lower(),)).fetchone()
    if not u or not u["is_active"] or not check_password_hash(u["password_hash"], password or ""):
        raise ServiceError("Wrong email or password.")
    return u

# ---------------- stations (FR4, FR5) ----------------
def list_stations(conn, query=None, only_active=True):
    sql = """SELECT s.*,
               (SELECT COUNT(*) FROM power_banks b WHERE b.station_id=s.station_id AND b.status='available') AS available,
               s.total_slots - (SELECT COUNT(*) FROM power_banks b WHERE b.station_id=s.station_id) AS free_slots
             FROM stations s WHERE 1=1"""
    args = []
    if only_active:
        sql += " AND s.status='active'"
    if query:
        sql += " AND (s.name LIKE ? OR s.area LIKE ?)"
        args += [f"%{query}%", f"%{query}%"]
    return conn.execute(sql + " ORDER BY s.name", args).fetchall()

def available_banks(conn, station_id):
    return conn.execute("SELECT * FROM power_banks WHERE station_id=? AND status='available'", (station_id,)).fetchall()

# ---------------- rent (UC4) ----------------
def get_active_rental(conn, user_id):
    return conn.execute("SELECT * FROM rentals WHERE user_id=? AND status IN ('active','overdue')", (user_id,)).fetchone()

def rent_power_bank(conn, user_id, qr_code, now=None, ctrl=None):
    now, ctrl = now or datetime.now(), ctrl or controller
    qr_code = (qr_code or "").strip().upper()
    with transaction(conn):
        bank = conn.execute("SELECT * FROM power_banks WHERE qr_code=?", (qr_code,)).fetchone()
        if not bank:
            raise ServiceError("Invalid QR code. Please scan again or type the code printed on the power bank.")
        if bank["status"] != "available" or bank["station_id"] is None:
            raise ServiceError("This power bank is not available. Please choose another one.")
        if get_active_rental(conn, user_id):
            raise ServiceError("You already have an active rental. Return it before renting another.")
        if refresh_balance(conn, user_id) > 0:
            raise ServiceError("You have an unpaid balance. Please pay it before renting.")
        if not ctrl.unlock(bank["bank_id"]):
            raise ServiceError("The station could not unlock the power bank. Nothing was charged. Please try again.")
        cur = conn.execute("INSERT INTO rentals (user_id,bank_id,start_station_id,start_time,status) VALUES (?,?,?,?, 'active')",
                           (user_id, bank["bank_id"], bank["station_id"], fmt(now)))
        conn.execute("UPDATE power_banks SET status='rented', station_id=NULL WHERE bank_id=?", (bank["bank_id"],))
        log(conn, cur.lastrowid, None, "active", user_id, "rented " + qr_code, now)
        return cur.lastrowid

# ---------------- return and pay (UC5) ----------------
def _finish_return(conn, rental, station_id, status_by, now, note):
    f = fee_for_minutes(rental_minutes(rental, now))
    conn.execute("""UPDATE rentals SET end_time=?, end_station_id=?, status='payment_pending', base_fee=?,
                    overdue_penalty=?, compensation_fee=?, penalty_applied=? WHERE rental_id=?""",
                 (fmt(now), station_id, f["base"], f["penalty"], f["compensation"], 1 if f["penalty"] else 0, rental["rental_id"]))
    conn.execute("UPDATE power_banks SET status='available', station_id=? WHERE bank_id=?", (station_id, rental["bank_id"]))
    log(conn, rental["rental_id"], rental["status"], "payment_pending", status_by, note, now)
    refresh_balance(conn, rental["user_id"])
    return f

def return_power_bank(conn, user_id, rental_id, station_id, now=None, ctrl=None):
    now, ctrl = now or datetime.now(), ctrl or controller
    with transaction(conn):
        r = conn.execute("SELECT * FROM rentals WHERE rental_id=? AND user_id=?", (rental_id, user_id)).fetchone()
        if not r or r["status"] not in ("active", "overdue"):
            raise ServiceError("There is no active rental to return.")
        st = conn.execute("SELECT * FROM stations WHERE station_id=?", (station_id,)).fetchone()
        if not st or st["status"] != "active":
            raise ServiceError("This station is not available for returns. Please choose another station.")
        if free_slots(conn, station_id) <= 0:
            raise ServiceError("This station has no free slot. Please try a nearby station; your rental stays active.")
        if not ctrl.open_slot(station_id):
            raise ServiceError("The return was not detected. Please insert the power bank again and retry.")
        return _finish_return(conn, r, station_id, user_id, now, f"returned to station {station_id}")

def pay_rental(conn, user_id, rental_id, decline=False, now=None):
    """Simulated Payment Service: approves unless `decline` is set (for demos and tests)."""
    now = now or datetime.now()
    with transaction(conn):
        r = conn.execute("SELECT * FROM rentals WHERE rental_id=? AND user_id=?", (rental_id, user_id)).fetchone()
        if not r or r["status"] not in ("payment_pending", "lost"):
            raise ServiceError("This rental has nothing to pay.")
        if conn.execute("SELECT 1 FROM payments WHERE rental_id=? AND status='approved'", (rental_id,)).fetchone():
            raise ServiceError("This rental is already paid.")
        amount = rental_total(r)
        status = "declined" if decline else "approved"
        conn.execute("INSERT INTO payments (rental_id,amount,status,paid_at) VALUES (?,?,?,?)",
                     (rental_id, amount, status, fmt(now)))
        if status == "approved" and r["status"] == "payment_pending":
            conn.execute("UPDATE rentals SET status='completed' WHERE rental_id=?", (rental_id,))
            log(conn, rental_id, "payment_pending", "completed", user_id, "payment approved", now)
        refresh_balance(conn, user_id)
        return {"approved": status == "approved", "amount": amount}

def user_rentals(conn, user_id):
    return conn.execute("""SELECT r.*, b.qr_code, s1.name AS start_name, s2.name AS end_name FROM rentals r
        JOIN power_banks b ON b.bank_id=r.bank_id JOIN stations s1 ON s1.station_id=r.start_station_id
        LEFT JOIN stations s2 ON s2.station_id=r.end_station_id WHERE r.user_id=? ORDER BY r.rental_id DESC""", (user_id,)).fetchall()

# ---------------- overdue (UC11, FR15-FR17) ----------------
def _mark_lost(conn, r, now, by, note, force_comp=False):
    f = fee_for_minutes(rental_minutes(r, now))
    comp = config.LOST_COMPENSATION if (force_comp or f["compensation"]) else 0.0
    conn.execute("""UPDATE rentals SET status='lost', end_time=?, base_fee=?, overdue_penalty=?, compensation_fee=?, penalty_applied=1
                    WHERE rental_id=?""", (fmt(now), f["base"], f["penalty"], comp, r["rental_id"]))
    conn.execute("UPDATE power_banks SET status='lost', station_id=NULL WHERE bank_id=?", (r["bank_id"],))
    log(conn, r["rental_id"], r["status"], "lost", by, note, now)
    refresh_balance(conn, r["user_id"])

def run_overdue_check(conn, now=None):
    """The Timer actor: flags rentals over 24 h as overdue (penalty applied once) and over 72 h as lost."""
    now = now or datetime.now()
    flagged = lost = 0
    with transaction(conn):
        for r in conn.execute("SELECT * FROM rentals WHERE status IN ('active','overdue')").fetchall():
            hours = rental_minutes(r, now) / 60
            if hours > config.LOST_HOURS:
                _mark_lost(conn, r, now, None, "auto: over 72 hours")
                lost += 1
            elif hours > config.OVERDUE_HOURS and r["status"] == "active":
                conn.execute("UPDATE rentals SET status='overdue', overdue_penalty=?, penalty_applied=1 WHERE rental_id=?",
                             (config.OVERDUE_PENALTY, r["rental_id"]))
                log(conn, r["rental_id"], "active", "overdue", None, "auto: over 24 hours", now)
                flagged += 1
    return {"flagged": flagged, "lost": lost}

# ---------------- admin (FR19-FR24) ----------------
def add_station(conn, name, area, slots):
    try:
        slots = int(slots)
    except (TypeError, ValueError):
        raise ServiceError("Slots must be a whole number.")
    if not (name or "").strip() or not (area or "").strip() or slots <= 0:
        raise ServiceError("Name, area and a positive number of slots are required.")
    conn.execute("INSERT INTO stations (name,area,total_slots) VALUES (?,?,?)", (name.strip(), area.strip(), slots))

def update_station(conn, station_id, name, area, slots):
    try:
        slots = int(slots)
    except (TypeError, ValueError):
        raise ServiceError("Slots must be a whole number.")
    used = conn.execute("SELECT COUNT(*) FROM power_banks WHERE station_id=?", (station_id,)).fetchone()[0]
    if not (name or "").strip() or not (area or "").strip() or slots < max(1, used):
        raise ServiceError(f"Name and area are required and slots cannot be below the {used} power banks stored there.")
    conn.execute("UPDATE stations SET name=?, area=?, total_slots=? WHERE station_id=?", (name.strip(), area.strip(), slots, station_id))

def toggle_station(conn, station_id):
    conn.execute("UPDATE stations SET status=CASE status WHEN 'active' THEN 'inactive' ELSE 'active' END WHERE station_id=?", (station_id,))

def add_power_bank(conn, qr, station_id):
    qr = (qr or "").strip().upper()
    if not qr:
        raise ServiceError("QR code is required.")
    if conn.execute("SELECT 1 FROM power_banks WHERE qr_code=?", (qr,)).fetchone():
        raise ServiceError("This QR code already exists.")
    station_id = int(station_id)
    if free_slots(conn, station_id) <= 0:
        raise ServiceError("This station has no free slot.")
    conn.execute("INSERT INTO power_banks (qr_code,station_id,status) VALUES (?,?, 'available')", (qr, station_id))

def set_bank_status(conn, bank_id, status):
    if status not in ("available", "faulty", "maintenance", "lost"):
        raise ServiceError("Invalid status.")
    b = conn.execute("SELECT * FROM power_banks WHERE bank_id=?", (bank_id,)).fetchone()
    if not b or b["status"] == "rented":
        raise ServiceError("A rented power bank cannot be changed here. Use the overdue page instead.")
    conn.execute("UPDATE power_banks SET status=? WHERE bank_id=?", (status, bank_id))

def all_banks(conn):
    return conn.execute("SELECT b.*, s.name AS station_name FROM power_banks b LEFT JOIN stations s ON s.station_id=b.station_id ORDER BY b.qr_code").fetchall()

def all_rentals(conn, status=None):
    sql = """SELECT r.*, u.full_name, u.email, b.qr_code FROM rentals r JOIN users u ON u.user_id=r.user_id
             JOIN power_banks b ON b.bank_id=r.bank_id"""
    args = []
    if status:
        sql += " WHERE r.status=?"; args.append(status)
    return conn.execute(sql + " ORDER BY r.rental_id DESC", args).fetchall()

def admin_mark_lost(conn, rental_id, admin_id, now=None):
    now = now or datetime.now()
    with transaction(conn):
        r = conn.execute("SELECT * FROM rentals WHERE rental_id=?", (rental_id,)).fetchone()
        if not r or r["status"] not in ("active", "overdue"):
            raise ServiceError("Only active or overdue rentals can be marked lost.")
        _mark_lost(conn, r, now, admin_id, "admin marked lost", force_comp=True)

def admin_close_rental(conn, rental_id, admin_id, now=None):
    """Device recovered: return it to the station it was rented from and bill the user."""
    now = now or datetime.now()
    with transaction(conn):
        r = conn.execute("SELECT * FROM rentals WHERE rental_id=?", (rental_id,)).fetchone()
        if not r or r["status"] not in ("active", "overdue"):
            raise ServiceError("Only active or overdue rentals can be closed.")
        if free_slots(conn, r["start_station_id"]) <= 0:
            raise ServiceError("The original station has no free slot.")
        _finish_return(conn, r, r["start_station_id"], admin_id, now, "admin closed rental")

def backdate_rental(conn, rental_id, hours):
    """DEMO TOOL: moves a rental's start time back so overdue handling can be shown quickly."""
    r = conn.execute("SELECT * FROM rentals WHERE rental_id=? AND status IN ('active','overdue')", (rental_id,)).fetchone()
    if not r:
        raise ServiceError("Only active or overdue rentals can be backdated.")
    conn.execute("UPDATE rentals SET start_time=? WHERE rental_id=?", (fmt(parse(r["start_time"]) - timedelta(hours=float(hours))), rental_id))

def dashboard_stats(conn):
    q = lambda sql: conn.execute(sql).fetchone()[0]
    return {"active": q("SELECT COUNT(*) FROM rentals WHERE status='active'"),
            "overdue": q("SELECT COUNT(*) FROM rentals WHERE status='overdue'"),
            "available": q("SELECT COUNT(*) FROM power_banks WHERE status='available'"),
            "banks": q("SELECT COUNT(*) FROM power_banks"),
            "revenue": q("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='approved'"),
            "users": q("SELECT COUNT(*) FROM users WHERE role='user'")}
