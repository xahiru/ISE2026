from ..extensions import db
from .base import MYSQL_TABLE_ARGS


class Role(db.Model):
    """Lookup table for the four system roles."""

    __tablename__ = "roles"
    __table_args__ = dict(MYSQL_TABLE_ARGS)

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False, unique=True)
    description = db.Column(db.String(100))

    def __repr__(self):
        return f"<Role {self.name}>"
