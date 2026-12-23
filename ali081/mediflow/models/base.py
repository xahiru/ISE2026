from ..extensions import db
from ..utils.time import utc_now_naive

# Every table: InnoDB (foreign keys, transactions) and utf8mb4 (full Unicode).
MYSQL_TABLE_ARGS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


class TimestampMixin:
    """created_at / updated_at stored as naive UTC (DEC-D)."""

    created_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive
    )
