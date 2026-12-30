"""Central time handling (DEC-D).

* Hospital scheduling uses the clinic time zone (default Asia/Shanghai).
* Audit and event timestamps are stored as naive UTC (MySQL DATETIME has no zone).
Always use these helpers; never call datetime.now()/utcnow() elsewhere.
"""

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from flask import current_app, has_app_context

UTC = timezone.utc
DEFAULT_CLINIC_TZ = "Asia/Shanghai"


def clinic_tz():
    name = current_app.config["CLINIC_TIMEZONE"] if has_app_context() else DEFAULT_CLINIC_TZ
    return ZoneInfo(name)


def utc_now() -> datetime:
    """Timezone-aware current time in UTC."""
    return datetime.now(UTC)


def utc_now_naive() -> datetime:
    """Naive UTC datetime for storing in DATETIME columns."""
    return utc_now().replace(tzinfo=None)


def to_clinic_time(value: datetime) -> datetime:
    """Convert a UTC datetime (naive values are assumed to be UTC) to clinic time."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(clinic_tz())


def clinic_to_utc_naive(local_value: datetime) -> datetime:
    """Convert a clinic-local datetime (naive = clinic time) to naive UTC."""
    if local_value.tzinfo is None:
        local_value = local_value.replace(tzinfo=clinic_tz())
    return local_value.astimezone(UTC).replace(tzinfo=None)


def clinic_now() -> datetime:
    return utc_now().astimezone(clinic_tz())


def clinic_today() -> date:
    return clinic_now().date()


def format_clinic(value, fmt="%Y-%m-%d %H:%M"):
    return "" if value is None else to_clinic_time(value).strftime(fmt)
