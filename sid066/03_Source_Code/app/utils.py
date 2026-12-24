"""Shared helpers: access control decorators, time slots, small formatters."""
from datetime import date, datetime, timedelta
from functools import wraps

from flask import abort, flash, redirect, request, session, url_for

# Clinic opening hours: 09:00 - 17:00, one patient every 30 minutes.
TIME_SLOTS = [
    "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
    "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30",
]

MAX_BOOKING_DAYS = 30


# ----------------------------------------------------------------- access
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def roles_required(*roles):
    """Require an authenticated user whose role is in *roles*."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please sign in to continue.", "warning")
                return redirect(url_for("auth.login", next=request.path))
            if session.get("role") not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def current_user():
    return {
        "id": session.get("user_id"),
        "role": session.get("role"),
        "name": session.get("full_name"),
    }


# ----------------------------------------------------------------- time
def parse_date(value, default=None):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return default


def next_days(count=MAX_BOOKING_DAYS, start=None):
    start = start or date.today()
    return [start + timedelta(days=i) for i in range(count)]


def weekday_name(d):
    return d.strftime("%a")


def free_slots(db, doctor_id, day):
    """Slots of *day* that no live appointment already occupies."""
    taken = {
        r["time_slot"]
        for r in db.execute(
            "SELECT time_slot FROM appointments WHERE doctor_id = ? AND appointment_date = ?"
            " AND status IN ('Booked', 'Checked-In', 'Completed')",
            (doctor_id, day),
        )
    }
    return [s for s in TIME_SLOTS if s not in taken]


def slot_is_free(db, doctor_id, day, slot):
    return slot in free_slots(db, doctor_id, day)


# ----------------------------------------------------------------- format
def money(value):
    try:
        return f"{float(value):,.2f}"
    except (TypeError, ValueError):
        return "0.00"


def pretty_date(value):
    d = parse_date(value)
    return d.strftime("%d %b %Y") if d else (value or "-")


def pretty_datetime(value):
    if not value:
        return "-"
    return str(value)[:16]
