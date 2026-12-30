"""Creates the Flask app and connects all parts together."""
import secrets
from flask import Flask, render_template, request, session, abort
from app.config import Config
from app import db


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    db.init_app(app)

    # ---- CSRF protection: every POST form must carry the session's secret token ----
    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        return session["csrf_token"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not secrets.compare_digest(sent, expected):
                abort(400)

    # ---- pages ----
    from app.routes import auth, passenger, driver, admin
    app.register_blueprint(auth.bp)
    app.register_blueprint(passenger.bp)
    app.register_blueprint(driver.bp)
    app.register_blueprint(admin.bp)

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400,
                               message="Bad request. Please go back, reload the page and try again."), 400

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", code=403,
                               message="You are not allowed to open this page."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404,
                               message="Page not found."), 404

    return app
