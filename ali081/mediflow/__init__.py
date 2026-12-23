"""MediFlow application factory."""

import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from config import ConfigurationError, describe_config, load_config

from .extensions import csrf, db, login_manager, migrate

PROJECT_ROOT = Path(__file__).resolve().parent.parent

__all__ = ["create_app", "ConfigurationError"]


def create_app(config_name=None, *, load_env=True, environ=None, overrides=None):
    """Create a configured Flask application.

    config_name: 'development' (default), 'testing' or 'production'.
                 If omitted the MEDIFLOW_ENV variable is used.
    load_env:    read PROJECT_ROOT/.env (never overrides real environment variables).
    environ:     mapping used instead of os.environ (used by tests for isolation).
    overrides:   extra config values (tests only; applied after validation).
    """
    if load_env:
        load_dotenv(PROJECT_ROOT / ".env", override=False)
    env = os.environ if environ is None else environ
    name = config_name or env.get("MEDIFLOW_ENV", "development")
    cfg = load_config(name, env)

    # templates/ and static/ live next to the package, so say so explicitly.
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
        static_url_path="/static",
    )
    app.config.update(cfg)
    if overrides:
        app.config.update(overrides)

    from .utils.logging_setup import configure_logging

    configure_logging(app)
    app.logger.info("Starting MediFlow with config: %s", describe_config(app.config))
    for warning in app.config.get("CONFIG_WARNINGS", []):
        app.logger.warning(warning)

    db.init_app(app)
    migrate.init_app(app, db, directory=str(PROJECT_ROOT / "migrations"))
    login_manager.init_app(app)
    csrf.init_app(app)
    from .routes.auth import AttemptLimiter

    app.extensions["mediflow_login_limiter"] = AttemptLimiter()
    login_manager.login_view = "auth.login"

    from . import models  # noqa: F401  (registers tables on db.metadata)
    from .cli import register_cli
    from .errors import register_error_handlers
    from .routes import register_blueprints
    from .security import register_security_headers
    from .templating import register_template_helpers

    register_blueprints(app)
    register_error_handlers(app)
    register_security_headers(app)
    register_template_helpers(app)
    register_cli(app)
    return app
