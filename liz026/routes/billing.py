from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required

from extensions import db
from models import Bill, Patient, Appointment


billing = Blueprint("billing", __name__)


# ==========================================
# BILL LIST
# ==========================================

@billing.route("/billing")
@login_required
def bill_list():

    bills = Bill.query.order_by(Bill.bill_date.desc()).all()

    return render_template(
        "billing.html",
        bills=bills
    )


# ==========================================
# ADD NEW BILL
# ==========================================

@billing.route("/billing/add", methods=["GET", "POST"])
@login_required
def add_bill():

    patients = Patient.query.order_by(Patient.full_name).all()
    appointments = Appointment.query.order_by(
        Appointment.appointment_date.desc()
    ).all()

    if request.method == "POST":

        bill_code = request.form.get("bill_code", "").strip()
        patient_id = request.form.get("patient_id", "").strip()
        appointment_id = request.form.get("appointment_id", "").strip()
        total_input = request.form.get("total_amount", "").strip()
        paid_input = request.form.get("paid_amount", "0").strip()
        description = request.form.get("description", "").strip()

        if not bill_code or not patient_id or not total_input:
            flash("Please complete all required fields.", "danger")
            return render_template(
                "add_bill.html",
                patients=patients,
                appointments=appointments
            )

        if Bill.query.filter_by(bill_code=bill_code).first():
            flash("This bill code already exists.", "danger")
            return render_template(
                "add_bill.html",
                patients=patients,
                appointments=appointments
            )

        try:
            total_amount = Decimal(total_input)
            paid_amount = Decimal(paid_input or "0")

            if not total_amount.is_finite() or not paid_amount.is_finite():
                raise InvalidOperation

            if total_amount <= 0 or paid_amount < 0:
                raise InvalidOperation

            if paid_amount > total_amount:
                raise InvalidOperation

            selected_patient = db.session.get(Patient, int(patient_id))

            if not selected_patient:
                raise ValueError("Invalid patient.")

            selected_appointment = None

            if appointment_id:
                selected_appointment = db.session.get(
                    Appointment, int(appointment_id)
                )

                if (
                    not selected_appointment
                    or selected_appointment.patient_id != selected_patient.id
                ):
                    raise ValueError(
                        "The selected appointment does not belong to this patient."
                    )

        except (InvalidOperation, ValueError, TypeError):
            flash(
                "Check the patient, appointment and payment amounts.",
                "danger"
            )
            return render_template(
                "add_bill.html",
                patients=patients,
                appointments=appointments
            )

        if paid_amount == total_amount:
            payment_status = "Paid"
        elif paid_amount > 0:
            payment_status = "Partial"
        else:
            payment_status = "Unpaid"

        bill = Bill(
            bill_code=bill_code,
            patient_id=selected_patient.id,
            appointment_id=(
                selected_appointment.id if selected_appointment else None
            ),
            total_amount=total_amount,
            paid_amount=paid_amount,
            payment_status=payment_status,
            description=description
        )

        db.session.add(bill)
        db.session.commit()

        flash("Bill created successfully!", "success")

        return redirect(url_for("billing.bill_list"))

    return render_template(
        "add_bill.html",
        patients=patients,
        appointments=appointments
    )


# ==========================================
# UPDATE PAYMENT
# ==========================================

@billing.route("/billing/update-payment/<int:bill_id>", methods=["POST"])
@login_required
def update_payment(bill_id):

    bill = db.session.get(Bill, bill_id)

    if not bill:
        flash("Bill not found.", "danger")
        return redirect(url_for("billing.bill_list"))

    try:
        paid_amount = Decimal(
            request.form.get("paid_amount", "").strip()
        )

        if not paid_amount.is_finite():
            raise InvalidOperation

        if paid_amount < 0 or paid_amount > bill.total_amount:
            raise InvalidOperation

    except (InvalidOperation, ValueError):
        flash("Please enter a valid payment amount.", "danger")
        return redirect(url_for("billing.bill_list"))

    bill.paid_amount = paid_amount

    if paid_amount == bill.total_amount:
        bill.payment_status = "Paid"
    elif paid_amount > 0:
        bill.payment_status = "Partial"
    else:
        bill.payment_status = "Unpaid"

    db.session.commit()

    flash("Payment updated successfully!", "success")

    return redirect(url_for("billing.bill_list"))
