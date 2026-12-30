import sqlalchemy as sa
from flask_login import UserMixin

from ..extensions import db, login_manager
from ..utils.security import hash_password, verify_password
from .base import MYSQL_TABLE_ARGS, TimestampMixin


class User(UserMixin, TimestampMixin, db.Model):
    """User account, role, password hash and active status."""

    __tablename__ = "users"
    __table_args__ = dict(MYSQL_TABLE_ARGS)

    id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False, index=True)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=sa.true())

    role = db.relationship("Role", backref=db.backref("users", lazy="dynamic"))

    doctor_profile = db.relationship("DoctorProfile", back_populates="user", uselist=False)

    def set_password(self, password):
        self.password_hash = hash_password(password)

    def check_password(self, password):
        return verify_password(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.id}>"  # never include e-mail or hash


@login_manager.user_loader
def load_user(user_id):
    try:
        user = db.session.get(User, int(user_id))
        return user if user is not None and user.is_active else None
    except (TypeError, ValueError):
        return None
