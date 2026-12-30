"""Academic billing simulation; never collects real payment credentials."""

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Appointment, Consultation, Invoice, PatientProfile, Payment
from .auth import roles_required

bp = Blueprint("billing", __name__, url_prefix="/billing")


def scoped_invoices():
    q = Invoice.query.join(Consultation).join(Appointment)
    if current_user.role.name == "patient":
        q = q.filter(
            Appointment.patient_id.in_(
                db.select(PatientProfile.id).where(PatientProfile.user_id == current_user.id)
            )
        )
    return q


@bp.get("/")
@roles_required("patient", "receptionist", "administrator")
def index():
    return render_template(
        "billing/index.html", invoices=scoped_invoices().order_by(Invoice.id.desc()).all()
    )


@bp.post("/<int:invoice_id>/pay")
@roles_required("patient", "receptionist")
def pay(invoice_id):
    # First authorize against the owning patient (or receptionist role).
    invoice = scoped_invoices().filter(Invoice.id == invoice_id).first_or_404()
    try:
        # Unique payment constraint prevents repeated payments, even across workers.
        if Payment.query.filter_by(invoice_id=invoice.id).first() is not None:
            abort(409)
        db.session.add(
            Payment(invoice_id=invoice.id, amount=invoice.amount, recorded_by=current_user.id)
        )
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        abort(409)
    flash("Simulated payment recorded. No real money was charged.", "success")
    return redirect(url_for("billing.index"))
