"""Centralised, safe error handling: users see generic messages, logs keep details."""

from flask import current_app, jsonify, render_template, request
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from .extensions import db

MESSAGES = {
    400: (
        "Bad request",
        "The request could not be understood. Please check your input and try again.",
    ),
    403: ("Access denied", "You do not have permission to view this page."),
    404: ("Page not found", "The page you are looking for does not exist or has moved."),
    405: ("Method not allowed", "This action is not allowed for this page."),
    413: ("Upload too large", "The submitted data is too large."),
    429: ("Too many requests", "Please wait a moment and try again."),
    500: (
        "Something went wrong",
        "An unexpected error occurred. It has been logged. Please try again later.",
    ),
    503: (
        "Service unavailable",
        "The service is temporarily unavailable. Please try again later.",
    ),
}


def _wants_json():
    return request.path.startswith("/api/") or request.path.startswith("/health")


def _respond(code, message=None):
    title, default_message = MESSAGES.get(code, ("Error", "The request could not be completed."))
    message = message or default_message
    if _wants_json():
        return jsonify(error={"code": code, "title": title, "message": message}), code
    try:
        return render_template("errors/error.html", code=code, title=title, message=message), code
    except Exception:  # last resort: never fail while reporting a failure
        return f"{code} {title}", code


def register_error_handlers(app):
    @app.errorhandler(CSRFError)
    def handle_csrf(error):
        return _respond(
            400, "Your form session expired or was invalid. Reload the page and try again."
        )

    @app.errorhandler(HTTPException)
    def handle_http(error):
        return _respond(error.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        if current_app.debug:  # development only: show the interactive debugger
            raise error
        current_app.logger.exception("Unhandled exception on %s %s", request.method, request.path)
        try:
            db.session.rollback()
        except Exception:
            pass
        return _respond(500)
