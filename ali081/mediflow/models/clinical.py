from ..extensions import db
from .base import MYSQL_TABLE_ARGS, TimestampMixin


class Consultation(TimestampMixin, db.Model):
    __tablename__ = "consultations"
    __table_args__ = dict(MYSQL_TABLE_ARGS)
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(
        db.Integer, db.ForeignKey("appointments.id"), nullable=False, unique=True
    )
    symptoms = db.Column(db.Text, nullable=False)
    diagnosis = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text, nullable=False)
    appointment = db.relationship("Appointment")
    prescriptions = db.relationship(
        "Prescription", back_populates="consultation", order_by="Prescription.id"
    )


class Prescription(TimestampMixin, db.Model):
    __tablename__ = "prescriptions"
    __table_args__ = dict(MYSQL_TABLE_ARGS)
    id = db.Column(db.Integer, primary_key=True)
    consultation_id = db.Column(
        db.Integer, db.ForeignKey("consultations.id"), nullable=False, index=True
    )
    medication = db.Column(db.String(160), nullable=False)
    instructions = db.Column(db.String(500), nullable=False)
    consultation = db.relationship("Consultation", back_populates="prescriptions")
