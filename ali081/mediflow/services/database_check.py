"""Database connectivity check with human-readable diagnostics (no secrets)."""

from dataclasses import dataclass
from typing import Optional

# MySQL / PyMySQL error numbers -> (category, hint for the developer)
MYSQL_ERRORS = {
    1045: ("access_denied", "MySQL rejected the user name or password in DATABASE_URL."),
    1044: (
        "no_privilege",
        "The MySQL user has no rights on this database. Re-run the GRANT statements in database/setup_mysql.sql.",
    ),
    1049: (
        "unknown_database",
        "The database named in DATABASE_URL does not exist. Create it with database/setup_mysql.sql.",
    ),
    1130: ("host_not_allowed", "MySQL does not allow this user to connect from this host."),
    2003: (
        "cannot_connect",
        "Cannot reach the MySQL server. Check that it is running and that the host/port in DATABASE_URL are correct.",
    ),
    2006: (
        "connection_lost",
        "The MySQL server closed the connection. Restart MySQL and try again.",
    ),
    2013: ("connection_lost", "The connection to MySQL was lost during the request. Try again."),
}


@dataclass(frozen=True)
class DatabaseCheck:
    ok: bool
    category: str  # 'ok' or an error category
    hint: str  # developer-facing hint (CLI only, never sent to browsers)
    server_version: Optional[str] = None
    dialect: Optional[str] = None


def classify_db_error(exc):
    """Map a driver/SQLAlchemy exception to (category, hint)."""
    orig = getattr(exc, "orig", exc)
    args = getattr(orig, "args", ())
    code = args[0] if args and isinstance(args[0], int) else None
    if code in MYSQL_ERRORS:
        return MYSQL_ERRORS[code]
    if isinstance(exc, ModuleNotFoundError):
        return (
            "driver_missing",
            "A database driver is missing. Run: pip install -r requirements.txt",
        )
    return (
        "unexpected",
        "The database check failed. See the application log for the error category.",
    )


def check_database():
    from flask import current_app
    from sqlalchemy import text

    from ..extensions import db

    try:
        dialect = db.engine.dialect.name
        query = "SELECT VERSION()" if dialect == "mysql" else "SELECT sqlite_version()"
        version = db.session.execute(text(query)).scalar()
        return DatabaseCheck(True, "ok", "Database connection works.", str(version), dialect)
    except Exception as exc:  # any failure means "not available"
        category, hint = classify_db_error(exc)
        current_app.logger.warning("Database check failed: category=%s", category)
        return DatabaseCheck(False, category, hint)
    finally:
        try:
            db.session.rollback()
        except Exception:
            pass
