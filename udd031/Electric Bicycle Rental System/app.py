"""Electric Bicycle Rental System - every page of the site lives here.

Run it with:  python app.py     then open http://127.0.0.1:5000

All the rules are decided in this file, the fee included. The two small scripts
in static/ only help the browser: scan.js reads a QR label, ride.js makes the
clock on the ride page move.
"""

import math
from datetime import datetime
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for

import analytics
import db
from security import check_password, hash_password

app = Flask(__name__)
app.secret_key = "change-this-key-before-you-submit"

FEE_PER_HALF_HOUR = 1.00     # CNY per started half hour
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
START_BALANCE = 20           # welcome credit of a new account
MIN_BATTERY = 10             # a bicycle below this percentage cannot be rented


# --- helpers ---------------------------------------------------------------

def now_text():
    """Current time as text, e.g. 2026-12-19 18:05:09."""
    return datetime.now().strftime(TIME_FORMAT)


def current_user():
    """The logged in user as a row, or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.query_one("SELECT * FROM users WHERE id = ?", (user_id,))


def back(page, message, kind="error"):
    """Show a message on the next page and go to that page."""
    flash(message, kind)
    return redirect(url_for(page))


def login_required(view):
    """Send the visitor to the login page when there is no session."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user():
            return back("login", "Please log in first.")
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    """Only an administrator may open the page."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user or user["role"] != "admin":
            return back("home", "Administrator access only.")
        return view(*args, **kwargs)
    return wrapper


def calculate_fee(start_time, end_time):
    """Return (minutes, fee) for a ride between two timestamps."""
    start = datetime.strptime(start_time, TIME_FORMAT)
    end = datetime.strptime(end_time, TIME_FORMAT)
    seconds = (end - start).total_seconds()

    minutes = max(1, int(math.ceil(seconds / 60.0)))     # a started minute counts
    half_hours = int(math.ceil(minutes / 30.0))         # a started half hour counts
    return minutes, round(half_hours * FEE_PER_HALF_HOUR, 2)


def active_rental_of(user_id):
    """The ride this user is on right now, or None."""
    return db.query_one(
        "SELECT * FROM rentals WHERE user_id = ? AND status = 'active'",
        (user_id,),
    )


@app.context_processor
def inject_user():
    """Values every template may use: the user, the initials, today's date."""
    user = current_user()
    initials = ""
    if user:
        initials = "".join(part[0] for part in user["name"].split()[:2]).upper()
    return {
        "me": user,
        "initials": initials,
        "today": datetime.now().strftime("%d %b %Y"),
    }


# --- accounts --------------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")

    if not name or not phone or len(password) < 6:
        return back("register", "Fill in every field. The password needs at least 6 characters.")
    if db.query_one("SELECT id FROM users WHERE phone = ?", (phone,)):
        return back("register", "This phone number is already registered.")

    db.execute(
        "INSERT INTO users (name, phone, password_hash, role, balance, created_at)"
        " VALUES (?, ?, ?, 'user', ?, ?)",
        (name, phone, hash_password(password), START_BALANCE, now_text()),
    )
    return back("login", "Account created. You start with a %.2f CNY welcome balance."
                % START_BALANCE, "ok")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")

    user = db.query_one("SELECT * FROM users WHERE phone = ?", (phone,))
    if not user or not check_password(password, user["password_hash"]):
        return back("login", "Wrong phone number or password.")

    session["user_id"] = user["id"]
    return back("home", "Welcome back, " + user["name"] + ".", "ok")


@app.route("/logout")
def logout():
    session.clear()
    return back("login", "You have logged out.", "ok")


@app.route("/topup", methods=["POST"])
@login_required
def topup():
    """Add credit without a payment gateway. The page has no link to this."""
    amount = request.form.get("amount", type=float) or 0
    if amount <= 0 or amount > 500:
        return back("history", "Enter an amount between 1 and 500.")

    db.execute(
        "UPDATE users SET balance = balance + ? WHERE id = ?",
        (amount, session["user_id"]),
    )
    return back("history", "Balance topped up by %.2f CNY." % amount, "ok")


# --- rider pages -----------------------------------------------------------

@app.route("/")
@login_required
def home():
    """Station list, the unlock box, and the rider's own numbers."""
    stations = db.query("""
        SELECT s.*,
               (SELECT COUNT(*) FROM bikes b
                 WHERE b.station_id = s.id AND b.status = 'available') AS available
        FROM stations s
        ORDER BY s.id
    """)
    ride = active_rental_of(session["user_id"])

    summary = db.query_one("""
        SELECT COUNT(*)              AS rides,
               COALESCE(SUM(fee), 0) AS spent,
               COALESCE(SUM(minutes), 0) AS minutes
        FROM rentals
        WHERE user_id = ? AND status = 'completed'
    """, (session["user_id"],))

    recent = db.query("""
        SELECT r.*, b.code, s.name AS end_name
        FROM rentals r
        JOIN bikes b ON b.id = r.bike_id
        LEFT JOIN stations s ON s.id = r.end_station_id
        WHERE r.user_id = ? AND r.status = 'completed'
        ORDER BY r.id DESC LIMIT 3
    """, (session["user_id"],))

    return render_template("home.html", stations=stations, ride=ride,
                           summary=summary, recent=recent)


@app.route("/unlock", methods=["POST"])
@login_required
def unlock():
    """Start a ride on the bicycle whose code was typed or scanned."""
    code = request.form.get("code", "").strip().upper()

    if active_rental_of(session["user_id"]):
        return back("ride", "You already have a ride in progress.")

    bike = db.query_one("SELECT * FROM bikes WHERE code = ?", (code,))
    if not bike and code.isdigit():
        bike = db.query_one("SELECT * FROM bikes WHERE code = ?", ("EB-" + code,))
    if not bike:
        return back("home", "No bicycle has the code %s. Codes look like EB-1001." % code)
    if bike["status"] == "maintenance":
        return back("home", "Bicycle %s is under maintenance." % bike["code"])
    if bike["status"] == "in_use":
        return back("home", "Bicycle %s is already being ridden." % bike["code"])
    if bike["battery"] < MIN_BATTERY:
        return back("home", "Battery of %s is too low to rent." % bike["code"])

    db.execute(
        "INSERT INTO rentals (user_id, bike_id, start_station_id, start_time, status)"
        " VALUES (?, ?, ?, ?, 'active')",
        (session["user_id"], bike["id"], bike["station_id"], now_text()),
    )
    db.execute(
        "UPDATE bikes SET status = 'in_use', station_id = NULL WHERE id = ?",
        (bike["id"],),
    )
    return back("ride", "Bicycle %s unlocked. Have a safe ride." % bike["code"], "ok")


@app.route("/ride")
@login_required
def ride():
    """The page shown while a ride is running."""
    rental = active_rental_of(session["user_id"])
    if not rental:
        return back("home", "You have no ride in progress.")

    minutes, fee = calculate_fee(rental["start_time"], now_text())

    return render_template(
        "ride.html",
        rental=rental,
        bike=db.query_one("SELECT * FROM bikes WHERE id = ?", (rental["bike_id"],)),
        start_station=db.query_one(
            "SELECT * FROM stations WHERE id = ?", (rental["start_station_id"],)),
        stations=db.query("SELECT * FROM stations ORDER BY id"),
        minutes=minutes,
        fee=fee,
    )


@app.route("/end-ride", methods=["POST"])
@login_required
def end_ride():
    """Lock the bicycle at a station, then charge the fee."""
    rental = active_rental_of(session["user_id"])
    if not rental:
        return back("home", "You have no ride in progress.")

    station_id = request.form.get("station_id", type=int)
    if not station_id:
        return back("ride", "Choose the station where you locked the bicycle.")

    user = current_user()
    end_time = now_text()
    minutes, fee = calculate_fee(rental["start_time"], end_time)

    if user["balance"] < fee:
        return back("ride", "Your balance is %.2f CNY but the ride costs %.2f CNY."
                    " Please add credit to the account first." % (user["balance"], fee))

    db.execute(
        "UPDATE rentals SET end_time = ?, minutes = ?, fee = ?,"
        " end_station_id = ?, status = 'completed' WHERE id = ?",
        (end_time, minutes, fee, station_id, rental["id"]),
    )
    db.execute(
        "UPDATE bikes SET status = 'available', station_id = ?,"
        " battery = MAX(battery - ?, 5) WHERE id = ?",
        (station_id, minutes, rental["bike_id"]),
    )
    db.execute(
        "UPDATE users SET balance = balance - ? WHERE id = ?", (fee, user["id"])
    )
    return back("history", "Ride finished. %d minutes, %.2f CNY paid." % (minutes, fee), "ok")


@app.route("/history")
@login_required
def history():
    """Profile page: the account details and every ride of this user."""
    rentals = db.query("""
        SELECT r.*, b.code,
               st1.name AS start_name, st2.name AS end_name
        FROM rentals r
        JOIN bikes b ON b.id = r.bike_id
        LEFT JOIN stations st1 ON st1.id = r.start_station_id
        LEFT JOIN stations st2 ON st2.id = r.end_station_id
        WHERE r.user_id = ?
        ORDER BY r.id DESC
    """, (session["user_id"],))

    return render_template("history.html", rentals=rentals)


# --- administrator pages ---------------------------------------------------

@app.route("/admin")
@admin_required
def admin():
    """Dashboard: four totals, rides per day, fleet status, station load."""
    week = analytics.week_series()
    fleet = analytics.fleet_summary()

    rides_week = sum(day["rides"] for day in week)
    revenue_week = round(sum(day["revenue"] for day in week), 2)
    riding_now = db.query_one(
        "SELECT COUNT(*) AS n FROM rentals WHERE status = 'active'")["n"]

    # label, value, unit, note, sparkline points
    kpis = [
        ("Revenue this week", "%.2f" % revenue_week, "CNY",
         "%d rides recorded" % rides_week,
         analytics.sparkline([day["revenue"] for day in week])),
        ("Rides today", week[-1]["rides"], "", "started since midnight",
         analytics.sparkline([day["rides"] for day in week])),
        ("Rides in progress", riding_now, "", "right now", ""),
        ("Available bicycles", fleet["counts"]["available"], "",
         "of %d in the fleet" % fleet["total"], ""),
    ]

    rentals = db.query("""
        SELECT r.*, u.name AS rider, b.code, s.name AS start_name
        FROM rentals r
        JOIN users u ON u.id = r.user_id
        JOIN bikes b ON b.id = r.bike_id
        LEFT JOIN stations s ON s.id = r.start_station_id
        ORDER BY r.id DESC LIMIT 8
    """)

    return render_template(
        "admin.html", kpis=kpis, week=week, fleet=fleet,
        occupancy=analytics.station_occupancy(),
        attention=analytics.attention_bikes(),
        stations=db.query("SELECT * FROM stations ORDER BY id"),
        rentals=rentals,
    )


@app.route("/admin/station/add", methods=["POST"])
@admin_required
def add_station():
    name = request.form.get("name", "").strip()
    address = request.form.get("address", "").strip()
    capacity = request.form.get("capacity", type=int) or 20

    if not name or not address:
        return back("admin", "Station name and address are both required.")

    db.execute("INSERT INTO stations (name, address, capacity) VALUES (?, ?, ?)",
               (name, address, capacity))
    return back("admin", "Station added.", "ok")


@app.route("/admin/bikes")
@admin_required
def admin_bikes():
    bikes = db.query("""
        SELECT b.*, s.name AS station_name
        FROM bikes b LEFT JOIN stations s ON s.id = b.station_id
        ORDER BY b.code
    """)
    return render_template(
        "admin_bikes.html", bikes=bikes,
        stations=db.query("SELECT * FROM stations ORDER BY id"),
    )


@app.route("/admin/bike/add", methods=["POST"])
@admin_required
def add_bike():
    code = request.form.get("code", "").strip().upper()
    station_id = request.form.get("station_id", type=int)
    battery = request.form.get("battery", type=int) or 100

    if not code or not station_id:
        return back("admin_bikes", "Bike code and station are both required.")
    if db.query_one("SELECT id FROM bikes WHERE code = ?", (code,)):
        return back("admin_bikes", "A bicycle with this code already exists.")

    db.execute(
        "INSERT INTO bikes (code, station_id, battery, status)"
        " VALUES (?, ?, ?, 'available')",
        (code, station_id, battery),
    )
    return back("admin_bikes", "Bicycle %s added." % code, "ok")


@app.route("/admin/bike/<int:bike_id>/status", methods=["POST"])
@admin_required
def change_bike_status(bike_id):
    new_status = request.form.get("status")
    if new_status not in ("available", "maintenance"):
        return back("admin_bikes", "Unknown status.")

    bike = db.query_one("SELECT * FROM bikes WHERE id = ?", (bike_id,))
    if not bike:
        return back("admin_bikes", "Bicycle not found.")
    if bike["status"] == "in_use":
        return back("admin_bikes", "A bicycle that is being ridden cannot be changed.")

    db.execute("UPDATE bikes SET status = ? WHERE id = ?", (new_status, bike_id))
    return back("admin_bikes", "Bicycle %s is now %s." % (bike["code"], new_status), "ok")


@app.route("/admin/bike/<int:bike_id>/move", methods=["POST"])
@admin_required
def move_bike(bike_id):
    station_id = request.form.get("station_id", type=int)
    if not station_id:
        return back("admin_bikes", "Choose a station first.")

    db.execute("UPDATE bikes SET station_id = ? WHERE id = ?", (station_id, bike_id))
    return back("admin_bikes", "Bicycle moved to the selected station.", "ok")


if __name__ == "__main__":
    db.create_tables()
    app.run(debug=True)
