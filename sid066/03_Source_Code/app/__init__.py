"""Application factory for MediCare HMS."""
import os

from flask import Flask, redirect, render_template, session, url_for

from . import db
from .utils import money, pretty_date, pretty_datetime, current_user


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-key-change-in-production"),
        DATABASE=os.path.join(app.instance_path, "hospital.db"),
        DEMO_MODE=os.environ.get("DEMO_MODE", "1") == "1",
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)

    # template filters and globals
    app.add_template_filter(money, "money")
    app.add_template_filter(pretty_date, "pretty_date")
    app.add_template_filter(pretty_datetime, "pretty_datetime")

    @app.context_processor
    def inject_common():
        from .db import get_db

        notices = []
        if session.get("user_id"):
            notices = get_db().execute(
                "SELECT * FROM notifications WHERE user_id = ? AND is_read = 0"
                " ORDER BY id DESC LIMIT 5",
                (session["user_id"],),
            ).fetchall()
        return {"user": current_user(), "notices": notices}

    # blueprints
    from . import auth, reception, doctor, patient, admin

    app.register_blueprint(auth.bp)
    app.register_blueprint(reception.bp)
    app.register_blueprint(doctor.bp)
    app.register_blueprint(patient.bp)
    app.register_blueprint(admin.bp)

    @app.route("/")
    def index():
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return redirect(url_for("auth.dashboard"))

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("error.html", code=403,
                               message="Your role is not allowed to open this page."), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404,
                               message="The page or record you asked for does not exist."), 404

    # create the database on first run
    with app.app_context():
        if not os.path.exists(app.config["DATABASE"]):
            db.new_db()

    return app
