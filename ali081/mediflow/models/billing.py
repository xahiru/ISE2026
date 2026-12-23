from ..extensions import db
from .base import MYSQL_TABLE_ARGS, TimestampMixin


class Invoice(TimestampMixin, db.Model):
    __tablename__ = "invoices"
    __table_args__ = dict(MYSQL_TABLE_ARGS)
    id = db.Column(db.Integer, primary_key=True)
    consultation_id = db.Column(
        db.Integer, db.ForeignKey("consultations.id"), nullable=False, unique=True
    )
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(3), nullable=False)
    consultation = db.relationship("Consultation")
    payment = db.relationship("Payment", back_populates="invoice", uselist=False)


class Payment(TimestampMixin, db.Model):
    __tablename__ = "payments"
    __table_args__ = dict(MYSQL_TABLE_ARGS)
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False, unique=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    invoice = db.relationship("Invoice", back_populates="payment")
