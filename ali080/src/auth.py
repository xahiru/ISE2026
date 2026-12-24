"""Authentication: patient registration, login, logout, role checks.

Requirements covered: FR-01, FR-02, FR-03, FR-26, FR-27, NFR-01, NFR-02, NFR-03.
"""
import functools
import sqlite3
from datetime import date, datetime, timedelta

from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db

bp = Blueprint("auth", __name__)

MAX_ATTEMPTS = 3      # UC-04: lock after 3 failed logins
LOCK_MINUTES = 5

# Where each role lands after logging in
HOME = {
    "patient": "patient.dashboard",
    "admin": "admin.home",
    "doctor": "doctor.home",
    "receptionist": "reception.home",
}


@bp.before_app_request
def load_logged_in_user():
    """Before every request: find out who is logged in (if anyone)."""
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        user = get_db().execute(
            "SELECT id, username, role, is_active FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if user is not None and user["is_active"]:
            g.user = user
        else:
            session.clear()


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(**kwargs)
    return wrapped


def role_required(*roles):
    """FR-02 / NFR-02: only the listed roles may open this page."""
    def decorator(view):
        @functools.wraps(view)
        def wrapped(**kwargs):
            if g.user is None:
                return redirect(url_for("auth.login"))
            if g.user["role"] not in roles:
                abort(403)
            return view(**kwargs)
        return wrapped
    return decorator


@bp.route("/register", methods=("GET", "POST"))
def register():
    """UC-04 steps 1-5: a new patient creates their own account."""
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        phone = request.form.get("phone", "").strip()
        dob = request.form.get("date_of_birth", "").strip()
        gender = request.form.get("gender", "")

        errors = []
        if not full_name:
            errors.append("Full name is required.")
        if len(username) < 3:
            errors.append("Username must be at least 3 characters.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")
        if not phone:
            errors.append("Phone number is required.")
        if gender not in ("Male", "Female", "Other"):
            errors.append("Please choose a gender.")
        try:
            if datetime.strptime(dob, "%Y-%m-%d").date() > date.today():
                errors.append("Date of birth cannot be in the future.")
        except ValueError:
            errors.append("Please enter a valid date of birth.")

        if not errors:
            db = get_db()
            try:
                cur = db.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'patient')",
                    (username, generate_password_hash(password)),   # NFR-01
                )
                cur2 = db.execute(
                    "INSERT INTO patients (user_id, full_name, date_of_birth, gender, phone) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (cur.lastrowid, full_name, dob, gender, phone),
                )
                db.commit()
            except sqlite3.IntegrityError:
                db.rollback()
                errors.append("That username is already taken.")
            else:
                flash(f"Account created. Your patient ID is {cur2.lastrowid}. Please log in.", "success")
                return redirect(url_for("auth.login"))

        for message in errors:
            flash(message, "error")

    return render_template("register.html", form=request.form)


@bp.route("/login", methods=("GET", "POST"))
def login():
    """UC-04 steps 6-7: check credentials, lock after 3 failures."""
    if g.user is not None:
        return redirect(url_for(HOME[g.user["role"]]))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        now = datetime.now()
        error = None

        if user is None or not user["is_active"]:
            error = "Invalid username or password."
        elif user["locked_until"] and datetime.fromisoformat(user["locked_until"]) > now:
            error = "Too many failed attempts. Please try again in a few minutes."
        elif not check_password_hash(user["password_hash"], password):
            attempts = user["failed_attempts"] + 1
            if attempts >= MAX_ATTEMPTS:
                locked_until = (now + timedelta(minutes=LOCK_MINUTES)).isoformat()
                db.execute("UPDATE users SET failed_attempts = 0, locked_until = ? WHERE id = ?",
                           (locked_until, user["id"]))
                error = f"Too many failed attempts. Login is locked for {LOCK_MINUTES} minutes."
            else:
                db.execute("UPDATE users SET failed_attempts = ? WHERE id = ?",
                           (attempts, user["id"]))
                error = "Invalid username or password."
            db.commit()

        if error is None:
            db.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?",
                       (user["id"],))
            db.commit()
            session.clear()
            session.permanent = True                 # 30-minute idle timeout (NFR-03)
            session["user_id"] = user["id"]
            return redirect(url_for(HOME[user["role"]]))

        flash(error, "error")

    return render_template("login.html")


@bp.route("/logout")
def logout():
    """FR-03 / NFR-03: end the session."""
    session.clear()
    return redirect(url_for("auth.login"))
