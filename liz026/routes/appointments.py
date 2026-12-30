from datetime import datetime, date

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import login_required

from extensions import db
from models import Appointment, Patient, Doctor


appointments = Blueprint("appointments", __name__)


@appointments.route("/appointments")
@login_required
def appointment_list():

    all_appointments = Appointment.query.order_by(
        Appointment.appointment_date.desc(),
        Appointment.appointment_time.desc()
    ).all()

    return render_template(
        "appointments.html",
        appointments=all_appointments
    )


@appointments.route("/appointments/add", methods=["GET", "POST"])
@login_required
def add_appointment():

    patients = Patient.query.order_by(
        Patient.full_name
    ).all()

    doctors = Doctor.query.order_by(
        Doctor.full_name
    ).all()

    if request.method == "POST":

        appointment_code = request.form.get(
            "appointment_code", ""
        ).strip()

        patient_id = request.form.get(
            "patient_id", ""
        ).strip()

        doctor_id = request.form.get(
            "doctor_id", ""
        ).strip()

        appointment_date = request.form.get(
            "appointment_date", ""
        ).strip()

        appointment_time = request.form.get(
            "appointment_time", ""
        ).strip()

        reason = request.form.get(
            "reason", ""
        ).strip()

        # 1. Required field validation
        if not all([
            appointment_code,
            patient_id,
            doctor_id,
            appointment_date,
            appointment_time
        ]):
            flash("Please complete all required fields.", "danger")
            return redirect(url_for("appointments.add_appointment"))

        # 2. Validate numeric IDs
        try:
            patient_id = int(patient_id)
            doctor_id = int(doctor_id)
        except ValueError:
            flash("Invalid patient or doctor selection.", "danger")
            return redirect(url_for("appointments.add_appointment"))

        # 3. Check duplicate appointment code
        existing_code = Appointment.query.filter_by(
            appointment_code=appointment_code
        ).first()

        if existing_code:
            flash("Appointment ID already exists.", "danger")
            return redirect(url_for("appointments.add_appointment"))

        # 4. Validate patient and doctor
        patient = db.session.get(Patient, patient_id)
        doctor = db.session.get(Doctor, doctor_id)

        if patient is None or doctor is None:
            flash("Invalid patient or doctor selected.", "danger")
            return redirect(url_for("appointments.add_appointment"))

        # 5. Validate appointment date
        try:
            selected_date = datetime.strptime(
                appointment_date, "%Y-%m-%d"
            ).date()
        except ValueError:
            flash("Invalid appointment date.", "danger")
            return redirect(url_for("appointments.add_appointment"))

        if selected_date < date.today():
            flash("Past appointments cannot be scheduled.", "danger")
            return redirect(url_for("appointments.add_appointment"))

        # 6. Validate appointment time
        try:
            datetime.strptime(appointment_time, "%H:%M")
        except ValueError:
            flash("Invalid appointment time.", "danger")
            return redirect(url_for("appointments.add_appointment"))

        # 7. Check doctor availability
        doctor_conflict = Appointment.query.filter_by(
            doctor_id=doctor.id,
            appointment_date=selected_date,
            appointment_time=appointment_time
        ).filter(
            Appointment.status != "Cancelled"
        ).first()

        if doctor_conflict:
            flash(
                "This doctor already has an appointment at that time.",
                "danger"
            )
            return redirect(url_for("appointments.add_appointment"))

        # 8. Check patient availability
        patient_conflict = Appointment.query.filter_by(
            patient_id=patient.id,
            appointment_date=selected_date,
            appointment_time=appointment_time
        ).filter(
            Appointment.status != "Cancelled"
        ).first()

        if patient_conflict:
            flash(
                "This patient already has an appointment at that time.",
                "danger"
            )
            return redirect(url_for("appointments.add_appointment"))

        # 9. Create appointment
        new_appointment = Appointment(
            appointment_code=appointment_code,
            patient_id=patient.id,
            doctor_id=doctor.id,
            appointment_date=selected_date,
            appointment_time=appointment_time,
            reason=reason,
            status="Scheduled"
        )

        try:
            db.session.add(new_appointment)
            db.session.commit()

            flash("Appointment added successfully!", "success")

        except Exception:
            db.session.rollback()
            flash(
                "Unable to save appointment. Please try again.",
                "danger"
            )

            return redirect(url_for("appointments.add_appointment"))

        return redirect(url_for("appointments.appointment_list"))

    return render_template(
        "add_appointment.html",
        patients=patients,
        doctors=doctors
    )
