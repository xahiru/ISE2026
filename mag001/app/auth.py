import random
from functools import wraps

from flask import (
    Blueprint, flash, g, redirect, render_template, request, session, url_for
)
from werkzeug.security import check_password_hash

from .models import create_user, get_user_by_username, get_user_by_id, get_account_by_user_id

bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("auth.login"))
        return view(**kwargs)
    return wrapped_view


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
    else:
        g.user = get_user_by_id(user_id)


@bp.route("/")
def index():
    if g.user:
        return redirect(url_for("banking.dashboard"))
    return render_template("index.html")


@bp.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        full_name = request.form.get("full_name", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        initial_deposit_raw = request.form.get("initial_deposit", "0").strip()
        error = None

        if not username:
            error = "Username is required."
        elif not full_name:
            error = "Full name is required."
        elif not password:
            error = "Password is required."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif password != confirm_password:
            error = "Passwords do not match."
        else:
            try:
                initial_deposit = float(initial_deposit_raw or 0)
                if initial_deposit < 0:
                    error = "Initial deposit cannot be negative."
            except ValueError:
                error = "Initial deposit must be a valid number."

        if error is None:
            existing = get_user_by_username(username)
            if existing is not None:
                error = "Username is already taken."
            else:
                create_user(username, full_name, password, initial_deposit)
                flash("Registration successful. Please log in.", "success")
                return redirect(url_for("auth.login"))

        flash(error, "error")

    return render_template("register.html")


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        error = None
        user = get_user_by_username(username)

        if not username or not password:
            error = "Username and password are required."
        elif user is None or not check_password_hash(user["password_hash"], password):
            error = "Invalid username or password."

        if error is None:
            otp = f"{random.randint(100000, 999999)}"
            session.clear()
            session["pending_user_id"] = user["id"]
            session["pending_username"] = user["username"]
            session["otp"] = otp
            session["otp_attempts"] = 0
            flash("Credentials verified. Enter the OTP to complete login.", "info")
            return redirect(url_for("auth.otp"))

        flash(error, "error")

    return render_template("login.html")


@bp.route("/otp", methods=("GET", "POST"))
def otp():
    pending_user_id = session.get("pending_user_id")
    pending_otp = session.get("otp")
    if not pending_user_id or not pending_otp:
        flash("Login session expired. Please log in again.", "error")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        entered = request.form.get("otp", "").strip()
        if not entered:
            flash("Please enter the OTP.", "error")
            return render_template("otp.html", demo_otp=pending_otp)

        session["otp_attempts"] = session.get("otp_attempts", 0) + 1
        if session["otp_attempts"] > 5:
            session.clear()
            flash("Too many invalid OTP attempts. Please log in again.", "error")
            return redirect(url_for("auth.login"))

        if entered != pending_otp:
            flash("Invalid OTP. Please try again.", "error")
            return render_template("otp.html", demo_otp=pending_otp)

        user = get_user_by_id(pending_user_id)
        if user is None:
            session.clear()
            flash("User not found. Please log in again.", "error")
            return redirect(url_for("auth.login"))

        session.clear()
        session["user_id"] = user["id"]
        flash("Login successful. Welcome!", "success")
        return redirect(url_for("banking.dashboard"))

    return render_template("otp.html", demo_otp=pending_otp)


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.index"))
