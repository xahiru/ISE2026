from flask import Blueprint, current_app, jsonify

from ..services.database_check import check_database
from ..utils.time import utc_now

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    """Public health check. Reports status only; error details stay in the log."""
    db_result = check_database()
    payload = {
        "status": "ok" if db_result.ok else "degraded",
        "application": "ok",
        "database": "ok" if db_result.ok else "unavailable",
        "name": current_app.config["APP_NAME"],
        "time_utc": utc_now().strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return jsonify(payload), (200 if db_result.ok else 503)
