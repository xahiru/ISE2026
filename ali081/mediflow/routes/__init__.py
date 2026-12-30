"""Register the application feature blueprints."""

from .appointments import bp as appointments_bp
from .auth import bp as auth_bp
from .billing import bp as billing_bp
from .clinical import bp as clinical_bp
from .health import bp as health_bp
from .hospital import bp as hospital_bp
from .main import bp as main_bp

BLUEPRINTS = (main_bp, health_bp, auth_bp, hospital_bp, appointments_bp, clinical_bp, billing_bp)


def register_blueprints(app):
    for blueprint in BLUEPRINTS:
        app.register_blueprint(blueprint)
