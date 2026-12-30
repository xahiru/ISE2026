from ..extensions import db
from .base import MYSQL_TABLE_ARGS, TimestampMixin


class Department(TimestampMixin, db.Model):
    __tablename__ = "departments"
    __table_args__ = dict(MYSQL_TABLE_ARGS)
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=False, default="")


class DoctorProfile(TimestampMixin, db.Model):
    __tablename__ = "doctor_profiles"
    __table_args__ = dict(MYSQL_TABLE_ARGS)
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    department_id = db.Column(
        db.Integer, db.ForeignKey("departments.id"), nullable=False, index=True
    )
    specialty = db.Column(db.String(100), nullable=False)
    user = db.relationship("User", back_populates="doctor_profile")
    department = db.relationship("Department")


class PatientProfile(TimestampMixin, db.Model):
    __tablename__ = "patient_profiles"
    __table_args__ = dict(MYSQL_TABLE_ARGS)
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=True)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(40), nullable=False, default="")
    user = db.relationship("User")


class DoctorSlot(TimestampMixin, db.Model):
    __tablename__ = "doctor_slots"
    __table_args__ = (db.UniqueConstraint("doctor_id", "starts_at"), dict(MYSQL_TABLE_ARGS))
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor_profiles.id"), nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False)  # naive UTC
    doctor = db.relationship("DoctorProfile")
