from ..extensions import db
from .base import MYSQL_TABLE_ARGS, TimestampMixin


class Appointment(TimestampMixin, db.Model):
    __tablename__ = "appointments"
    __table_args__ = (
        db.UniqueConstraint("slot_id"),
        db.UniqueConstraint("patient_id", "active_start"),
        dict(MYSQL_TABLE_ARGS),
    )
    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("doctor_slots.id"), nullable=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient_profiles.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor_profiles.id"), nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False)
    active_start = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(24), nullable=False, default="booked")
    patient = db.relationship("PatientProfile")
    doctor = db.relationship("DoctorProfile")
    slot = db.relationship("DoctorSlot")
