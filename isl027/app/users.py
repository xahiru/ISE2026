from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash
from . import db, login

ROLES = ("Student", "Teacher", "Lab Staff", "Admin")


class User(UserMixin, db.Model):
    __tablename__ = "users"
    # Either identity field may be omitted, but the database requires at least one.
    __table_args__ = (
        db.CheckConstraint(
            "email IS NOT NULL OR university_id IS NOT NULL",
            name="chk_users_identity",
        ),
    )
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    university_id = db.Column(db.String(40), unique=True, nullable=True)
    email = db.Column(db.String(160), unique=True, nullable=True)
    email_verified = db.Column(db.Boolean, nullable=False, default=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(*ROLES), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login.user_loader
def load_user(user_id):
    # Disabling an account also prevents use of existing sessions.
    user = db.session.get(User, int(user_id))
    return user if user and user.is_active else None


# Each recipient has a separate notification row so reading a message affects only that account.
class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    recipient_id = db.Column(db.ForeignKey("users.id"), nullable=False)
    message = db.Column(db.String(220), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())


# Send notifications to eligible active managers, excluding the actor.
def notify_managers(message, admins_only=False, exclude=None):
    # The caller commits these notifications together with the change that triggered them.
    roles = ("Admin",) if admins_only else ("Admin", "Lab Staff")
    for user in User.query.filter(User.role.in_(roles), User.is_active.is_(True)):
        if user.id != exclude:
            db.session.add(Notification(recipient_id=user.id, message=message))
