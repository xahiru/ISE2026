"""Decorator that protects pages by login and role (FR-03)."""
from functools import wraps
from flask import session, redirect, url_for, flash, abort
from app.db import fetch_one


def login_required(*roles):
    """Use as @login_required("PASSENGER") or @login_required("DRIVER", "ADMIN").
    Always write the brackets, even for no roles: @login_required()."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in first.", "error")
                return redirect(url_for("auth.login"))

            # Check the account is still ACTIVE (an admin may have suspended it)
            row = fetch_one("SELECT account_status FROM users WHERE id = %s",
                            (session["user_id"],))
            if row is None or row["account_status"] != "ACTIVE":
                session.clear()
                flash("Your account is not active. Please contact support.", "error")
                return redirect(url_for("auth.login"))

            # Wrong role -> 403 Forbidden
            if roles and session.get("role") not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator
