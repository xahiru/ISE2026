from flask import abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user
from . import db, field, web
from .users import User
import re
from sqlalchemy.exc import IntegrityError

# Password validation and login
def password_input():
    password = request.form.get("password", "")
    if not 8 <= len(password) <= 128:
        abort(400, description="Use a password of 8 to 128 characters.")
    return password


# Keep signed-in users out of guest-only authentication pages.
@web.before_request
def redirect_signed_in_user():
    if request.endpoint in ("web.signin", "web.register", "web.forgot_password"):
        if current_user.is_authenticated:
            return redirect(url_for("web.home"))


@web.route("/login", methods=["GET", "POST"])
def signin():
    if request.method == "POST":
        # Match the selected role and registered identity before authenticating.
        role = request.form.get("role")
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        if role not in ("Student", "Teacher", "Lab Staff", "Admin") or not identity or len(identity) > 160 or not 0 < len(password) <= 128:
            flash("Select your account type and enter your email or ID and password.")
            return render_template("auth.html")
        filters = {"email": identity.lower()} if "@" in identity else {"university_id": identity}
        user = User.query.filter_by(role=role, **filters).first()
        if user and user.check_password(password):
            if not user.is_active:
                flash("Your account is inactive or awaiting administrator approval.")
                return render_template("auth.html")
            session.clear()
            login_user(user)
            return redirect(url_for("web.home"))
        flash("Check your account type, registered email or ID, and password.")
    return render_template("auth.html")


# Account registration
@web.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("auth.html", register=True)
    role = request.form.get("role")
    # Administrator access cannot be requested through self-registration.
    if role not in ("Student", "Teacher", "Lab Staff"):
        abort(400, description="Invalid account type.")
    identity = field("identity", 160)
    email = identity.lower() if "@" in identity else None
    university_id = None if email else identity
    if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        abort(400, description="Enter a valid email address.")
    if university_id and not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", university_id):
        abort(400, description="Enter a valid ID (letters, numbers, hyphens or underscores).")
    password = password_input()
    if password != request.form.get("confirm_password"):
        abort(400, description="Passwords do not match.")
    user = User(
        name=field("name", 80), email=email, university_id=university_id,
        role=role, is_active=role == "Student",
    )
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    # A concurrent registration can claim the same identity before this transaction commits.
    except IntegrityError:
        db.session.rollback()
        flash("This email or ID is already registered.")
        return render_template("auth.html", register=True), 409
    flash("Account created." if user.is_active else "Account created. Await administrator approval.")
    return redirect(url_for("web.signin"))


# Profile and email / ID binding
@web.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        # Read the latest identity fields under lock before deciding which ones can still be bound.
        user = User.query.filter_by(id=current_user.id).with_for_update().populate_existing().one()
        if not user.check_password(password_input()):
            abort(400, description="Incorrect password.")
        email = request.form.get("email", "").strip().lower()
        identity = request.form.get("university_id", "").strip()
        if email and not user.email:
            if len(email) > 160 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                abort(400, description="Invalid email.")
            user.email, user.email_verified = email, False
        if identity and not user.university_id:
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", identity):
                abort(400, description="Invalid ID.")
            user.university_id = identity
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            abort(409, description="Email or ID already registered.")
        flash("Profile saved.")
    return render_template("profile.html"), 200, {"Cache-Control": "no-store"}


# Forgot password
@web.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    # Local academic reset only; administrator accounts are excluded.
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        if not 0 < len(identity) <= 160 or not 8 <= len(password) <= 128:
            flash("Enter a valid registered email or ID and a password of 8 to 128 characters.")
        elif password != request.form.get("confirm_password"):
            flash("Passwords do not match.")
        else:
            filters = {"email": identity.lower()} if "@" in identity else {"university_id": identity}
            user = User.query.filter_by(is_active=True, **filters).with_for_update().first()
            if not user or user.role == "Admin":
                flash("No eligible account found. Check your registered email or ID and account status.")
            else:
                user.set_password(password)
                db.session.commit()
                flash("Password changed. Please sign in.")
                return redirect(url_for("web.signin"))
        return render_template("auth.html", recovery=True), 400
    return render_template("auth.html", recovery=True)
