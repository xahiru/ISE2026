import os
from datetime import datetime

from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY="dev-secret-key-change-for-demo",
        DATABASE=os.path.join(app.instance_path, "bank.db"),
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    from . import db
    db.init_app(app)

    from .auth import bp as auth_bp
    from .banking import bp as banking_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(banking_bp)

    app.add_url_rule("/", endpoint="index")

    @app.template_filter("money")
    def money(value):
        try:
            return f"${float(value):,.2f}"
        except (TypeError, ValueError):
            return f"${value}"

    @app.template_filter("humandate")
    def human_date(value):
        text = str(value or "").strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(text, fmt).strftime("%d %b %Y")
            except ValueError:
                continue
        return text

    @app.cli.command("init-db")
    def init_db_command():
        db.init_db()
        print("Initialized the database.")

    # Ensure DB exists for simple local runs
    with app.app_context():
        db.init_db()

    return app
