"""Account registration and role-protected pages."""

import re
import time
from collections import OrderedDict
from functools import wraps
from threading import Lock

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from ..constants import ROLE_PATIENT, ROLES
from ..extensions import db
from ..models import Role, User

bp = Blueprint("auth", __name__)


def validate_identity(name, email):
    if not 1 <= len(name) <= 100:
        raise ValueError("Enter a name of 1–100 characters.")
    if len(email) > 120 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Enter a valid email address.")


def validate_password(password):
    if not 15 <= len(password) <= 128:
        raise ValueError("Use a password of 15–128 characters.")


def validate_account(name, email, password):
    validate_identity(name, email)
    validate_password(password)


def build_account(name, email, password, role_name):
    """Validate a new account without committing; callers own the transaction."""
    name, email = name.strip(), email.strip().lower()
    validate_account(name, email, password)
    if role_name not in ROLES:
        raise ValueError("Invalid role.")
    role = Role.query.filter_by(name=role_name).one_or_none()
    if role is None:
        raise ValueError("Account setup is unavailable. Apply database migrations.")
    if User.query.filter_by(email=email).first():
        raise ValueError("Account could not be created with these details.")
    user = User(full_name=name, email=email, role=role)
    user.set_password(password)
    return user


def create_account(name, email, password, role_name):
    user = build_account(name, email, password, role_name)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ValueError("Account could not be created with these details.") from None
    return user


def roles_required(*roles):
    def decorate(fn):
        @wraps(fn)
        @login_required
        def protected(*args, **kwargs):
            if not current_user.is_active or current_user.role.name not in roles:
                abort(403)
            return fn(*args, **kwargs)

        return protected

    return decorate


class AttemptLimiter:
    """Bounded, process-local login throttle. Not a distributed production limiter."""

    def __init__(self):
        self.entries = OrderedDict()
        self.lock = Lock()

    def allow(self, key):
        now = time.monotonic()
        with self.lock:
            start, count = self.entries.get(key, (now, 0))
            if now - start >= 300:
                start, count = now, 0
            self.entries[key] = (start, count + 1)
            self.entries.move_to_end(key)
            while len(self.entries) > 4096:
                self.entries.popitem(last=False)
            return count < 10


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    if request.method == "POST":
        try:
            if request.form.get("role", ROLE_PATIENT) != ROLE_PATIENT:
                abort(400)
            password = request.form.get("password", "")
            if password != request.form.get("confirm", ""):
                raise ValueError("Passwords do not match.")
            create_account(
                request.form.get("full_name", ""),
                request.form.get("email", ""),
                password,
                ROLE_PATIENT,
            )
        except ValueError as exc:
            return render_template("auth/form.html", register=True, error=str(exc)), 400
        flash("Account created. Please sign in.")
        return redirect(url_for("auth.login"))
    return render_template("auth/form.html", register=True)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    if request.method == "POST":
        limiter = current_app.extensions["mediflow_login_limiter"]
        if not limiter.allow(request.remote_addr or "unknown"):
            return render_template(
                "auth/form.html", error="Too many attempts. Try again in five minutes."
            ), 429
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).one_or_none() if len(email) <= 120 else None
        if (
            not user
            or not 1 <= len(password) <= 128
            or not user.check_password(password)
            or not user.is_active
            or user.role.name not in ROLES
        ):
            return render_template(
                "auth/form.html", error="Invalid email or password, or account unavailable."
            ), 401
        session.clear()
        g.pop("csrf_token", None)
        login_user(user)
        # Intentionally ignore next: only redirect to a known internal endpoint.
        return redirect(url_for("auth.dashboard"))
    return render_template("auth/form.html")


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    g.pop("csrf_token", None)
    return redirect(url_for("auth.login"))


@bp.get("/dashboard")
@login_required
def dashboard():
    role = current_user.role.name
    if role not in ROLES:
        abort(403)
    return redirect(url_for("auth.role_dashboard", role=role))


@bp.get("/dashboard/<role>")
@login_required
def role_dashboard(role):
    if role not in ROLES or current_user.role.name != role:
        abort(403)
    from ..dashboard import (
        administrator_overview,
        dashboard_data,
        weekly_appointments,
        workspace_overview,
    )

    metrics, statuses, upcoming = dashboard_data(current_user)
    return render_template(
        "auth/dashboard.html",
        role=role,
        metrics=metrics,
        statuses=statuses,
        upcoming=upcoming,
        weekly=weekly_appointments(current_user),
        admin=administrator_overview(current_user),
        workspace=workspace_overview(current_user),
    )
