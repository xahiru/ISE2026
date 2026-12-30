"""Protection against cross-site request forgery (CSRF).

Every form that changes data carries a hidden random token. The server compares it with
the token stored in the user's session and rejects the request if they differ, so another
website cannot make a logged-in user's browser submit a form on their behalf.
Covers NFR-02 (access control) and the secure-deployment goals.
"""
import secrets

from flask import abort, request, session


def csrf_token():
    """The token for this session (created on first use). Used in templates."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return session["csrf_token"]


def init_app(app):
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if not app.config.get("CSRF_ENABLED", True):          # switched off only in unit tests
            return
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            sent = request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not secrets.compare_digest(sent, expected):
                abort(400)
