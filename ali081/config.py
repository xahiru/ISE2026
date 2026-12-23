"""MediFlow configuration.

Uses only the Python standard library so it can be validated before any
third-party package is imported.  Nothing here silently falls back to another
database: a missing or invalid setting raises ConfigurationError with a clear,
secret-free message.
"""

import os
from datetime import timedelta
from urllib.parse import parse_qs, unquote, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PLACEHOLDER = "CHANGE_ME"
VALID_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
CONFIG_NAMES = ("development", "testing", "production")
TESTING_SECRET_KEY = "testing-only-key-not-a-secret"


class ConfigurationError(RuntimeError):
    """Raised when configuration is missing or unsafe. Never contains secrets."""


# ---------------------------------------------------------------- helpers
def _get(env, name, default=None):
    value = env.get(name)
    if value is None or not str(value).strip():
        return default
    return str(value).strip()


def parse_db_url(url):
    """Split a database URL into parts without importing SQLAlchemy."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise ConfigurationError(
            "The database URL is not a valid URL. Check special characters in the password (they must be URL-encoded)."
        ) from exc
    return {
        "scheme": parts.scheme,
        "user": unquote(parts.username or ""),
        "password": unquote(parts.password or ""),
        "host": parts.hostname or "",
        "port": port,
        "database": parts.path.lstrip("/"),
        "query": parse_qs(parts.query),
    }


def mask_db_url(url):
    """Return the URL with the password replaced, safe for logs."""
    try:
        parts = urlsplit(url)
        userinfo, at, host = parts.netloc.rpartition("@")
        if not at or ":" not in userinfo:
            return url
        user = userinfo.split(":", 1)[0]
        return parts._replace(netloc=f"{user}:***@{host}").geturl()
    except Exception:  # never let masking break logging
        return "<unparseable database url>"


def validate_mysql_url(url, var_name, *, forbid_root=False):
    """Validate a MySQL URL. Returns (parsed_parts, warnings)."""
    parts = parse_db_url(url)
    warnings = []
    if parts["scheme"] != "mysql+pymysql":
        raise ConfigurationError(
            f"{var_name} must start with 'mysql+pymysql://'. MediFlow uses MySQL 8; "
            "it never falls back to SQLite or another database automatically."
        )
    if not parts["host"] or not parts["database"]:
        raise ConfigurationError(
            f"{var_name} must include a host and a database name, e.g. mysql+pymysql://user:pass@localhost:3306/mediflow?charset=utf8mb4"
        )
    if PLACEHOLDER in url or PLACEHOLDER in parts["password"] or PLACEHOLDER in parts["user"]:
        raise ConfigurationError(
            f"{var_name} still contains a CHANGE_ME placeholder. Replace it with the real local value in your .env file."
        )
    if not parts["password"]:
        raise ConfigurationError(
            f"{var_name} has no password. Create a dedicated MySQL user with a password (see README)."
        )
    charset = (parts["query"].get("charset") or [""])[0].lower()
    if charset != "utf8mb4":
        raise ConfigurationError(
            f"{var_name} must include '?charset=utf8mb4' so all characters are stored correctly."
        )
    if parts["user"].lower() == "root":
        if forbid_root:
            raise ConfigurationError(
                f"{var_name} must not use the MySQL root account in production."
            )
        warnings.append(
            f"{var_name} uses the MySQL root account. Use the restricted 'mediflow_app' user instead."
        )
    return parts, warnings


def _secret_key(env, *, min_length):
    key = _get(env, "SECRET_KEY")
    if not key:
        raise ConfigurationError(
            'SECRET_KEY is not set. Generate one with: python -c "import secrets; print(secrets.token_hex(32))" and put it in .env'
        )
    if PLACEHOLDER in key:
        raise ConfigurationError(
            "SECRET_KEY still contains the CHANGE_ME placeholder. Generate a real value (see README)."
        )
    if len(key) < min_length:
        raise ConfigurationError(f"SECRET_KEY is too short (minimum {min_length} characters).")
    return key


def _common(env):
    log_level = (_get(env, "LOG_LEVEL", "INFO")).upper()
    if log_level not in VALID_LOG_LEVELS:
        raise ConfigurationError(f"LOG_LEVEL must be one of {', '.join(VALID_LOG_LEVELS)}.")
    tz = _get(env, "CLINIC_TIMEZONE", "Asia/Shanghai")
    try:
        ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ConfigurationError(
            f"CLINIC_TIMEZONE '{tz}' is not a known time zone. On Windows run: pip install tzdata"
        ) from exc
    return {
        "APP_NAME": "MediFlow",
        "APP_TAGLINE": "Smart Hospital Management and Patient Care System",
        "CLINIC_TIMEZONE": tz,  # DEC-D: hospital scheduling time
        "CURRENCY": "CNY",
        "LOG_LEVEL": log_level,
        "DEBUG": False,
        "TESTING": False,
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": False,
        "SESSION_REFRESH_EACH_REQUEST": True,
        "PERMANENT_SESSION_LIFETIME": timedelta(minutes=30),  # NFR-SEC-06 idle timeout
        "WTF_CSRF_ENABLED": True,
        "WTF_CSRF_TIME_LIMIT": 3600,
        "MAX_CONTENT_LENGTH": 1024 * 1024,
        "CONFIG_WARNINGS": [],
    }


def _engine_options(scheme):
    options = {"pool_pre_ping": True, "pool_recycle": 280}
    if scheme.startswith("mysql"):
        options["connect_args"] = {"connect_timeout": 5}
    return options


# ---------------------------------------------------------------- loaders
def _development(env):
    cfg = _common(env)
    url = _get(env, "DATABASE_URL")
    if not url:
        raise ConfigurationError(
            "DATABASE_URL is not set. Copy .env.example to .env and fill in the MySQL connection (see README)."
        )
    parts, warnings = validate_mysql_url(url, "DATABASE_URL")
    cfg.update(
        ENV_NAME="development",
        DEBUG=True,
        SECRET_KEY=_secret_key(env, min_length=16),
        SQLALCHEMY_DATABASE_URI=url,
        DB_BACKEND="mysql",
        SQLALCHEMY_ENGINE_OPTIONS=_engine_options(parts["scheme"]),
    )
    cfg["CONFIG_WARNINGS"].extend(warnings)
    return cfg


def _production(env):
    cfg = _common(env)
    url = _get(env, "DATABASE_URL")
    if not url:
        raise ConfigurationError("DATABASE_URL is not set.")
    parts, _ = validate_mysql_url(url, "DATABASE_URL", forbid_root=True)
    cfg.update(
        ENV_NAME="production",
        DEBUG=False,
        SECRET_KEY=_secret_key(env, min_length=32),
        SQLALCHEMY_DATABASE_URI=url,
        DB_BACKEND="mysql",
        SQLALCHEMY_ENGINE_OPTIONS=_engine_options(parts["scheme"]),
        SESSION_COOKIE_SECURE=True,
        PREFERRED_URL_SCHEME="https",
    )
    return cfg


def _testing(env):
    """Testing never reads DATABASE_URL except to refuse sharing it."""
    cfg = _common(env)
    dev_url = _get(env, "DATABASE_URL")
    test_url = _get(env, "TEST_DATABASE_URL", "sqlite:///:memory:")
    if dev_url and test_url == dev_url:
        raise ConfigurationError(
            "TEST_DATABASE_URL must not be the same as DATABASE_URL. Tests must never touch the development database."
        )
    if test_url.startswith("sqlite:///"):
        backend, opts = "sqlite", {}
    else:
        parts, warnings = validate_mysql_url(test_url, "TEST_DATABASE_URL")
        if not parts["database"].endswith("_test"):
            raise ConfigurationError(
                "TEST_DATABASE_URL must point to a database whose name ends with '_test' (e.g. mediflow_test)."
            )
        if (
            dev_url
            and parse_db_url(dev_url)["database"] == parts["database"]
            and parse_db_url(dev_url)["host"] == parts["host"]
        ):
            raise ConfigurationError(
                "TEST_DATABASE_URL must use a different database from DATABASE_URL."
            )
        cfg["CONFIG_WARNINGS"].extend(warnings)
        backend, opts = "mysql", _engine_options(parts["scheme"])
    cfg.update(
        ENV_NAME="testing",
        TESTING=True,
        SECRET_KEY=TESTING_SECRET_KEY,
        SQLALCHEMY_DATABASE_URI=test_url,
        DB_BACKEND=backend,
        SQLALCHEMY_ENGINE_OPTIONS=opts,
        PROPAGATE_EXCEPTIONS=False,
    )
    return cfg


_LOADERS = {"development": _development, "testing": _testing, "production": _production}


def load_config(name="development", environ=None):
    """Build and validate the configuration dictionary for `name`."""
    env = os.environ if environ is None else environ
    if name not in _LOADERS:
        raise ConfigurationError(
            f"Unknown configuration '{name}'. Use one of: {', '.join(CONFIG_NAMES)}."
        )
    return _LOADERS[name](env)


def describe_config(cfg):
    """Return a log-safe summary (no secret key, masked database password)."""
    return {
        "environment": cfg.get("ENV_NAME"),
        "debug": cfg.get("DEBUG"),
        "testing": cfg.get("TESTING"),
        "database_backend": cfg.get("DB_BACKEND"),
        "database": mask_db_url(cfg.get("SQLALCHEMY_DATABASE_URI", "")),
        "timezone": cfg.get("CLINIC_TIMEZONE"),
        "secure_cookies": cfg.get("SESSION_COOKIE_SECURE"),
    }
