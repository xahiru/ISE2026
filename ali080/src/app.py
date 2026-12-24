"""Hospital Management System - application entry point.

Development:  python seed.py   (once)   then   python app.py
Production:   see docs/deployment/deployment-guide.md   (wsgi.py is the entry point)
"""
import os
from datetime import timedelta

from flask import Flask, g, redirect, render_template, url_for

import admin
import appointments
import auth
import db
import doctor
import patient
import reception
import security


def create_app(test_config=None):
    app = Flask(__name__)
    production = os.environ.get("HMS_ENV") == "production"
    secret_key = os.environ.get("SECRET_KEY")
    if production and not secret_key:
        raise RuntimeError("Set the SECRET_KEY environment variable before running in production.")

    app.config.from_mapping(
        SECRET_KEY=secret_key or "dev-only-change-me",
        DATABASE=os.environ.get("DATABASE_PATH") or os.path.join(app.instance_path, "hms.sqlite"),
        CSRF_ENABLED=True,
        SESSION_COOKIE_HTTPONLY=True,                    # JavaScript cannot read the cookie
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("HMS_COOKIE_SECURE") == "1",   # set to 1 when using HTTPS
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),                   # logged out after 30 min idle
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(os.path.dirname(app.config["DATABASE"]) or ".", exist_ok=True)

    db.init_app(app)
    security.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(patient.bp)
    app.register_blueprint(appointments.bp)
    app.register_blueprint(doctor.bp)
    app.register_blueprint(reception.bp)
    app.register_blueprint(admin.bp)

    @app.route("/")
    def index():
        if g.user is None:
            return redirect(url_for("auth.login"))
        return redirect(url_for(auth.HOME[g.user["role"]]))

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("400.html"), 400

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    return app


if __name__ == "__main__":
    create_app().run(debug=True)       # development only - never use debug mode in production
