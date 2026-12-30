from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import MedicalRecord, Patient, Doctor, Appointment


medical_records = Blueprint("medical_records", __name__)


@medical_records.route("/medical-records")
@login_required
def record_list():
    records = MedicalRecord.query.order_by(
        MedicalRecord.record_date.desc()
    ).all()

    return render_template("medical_records.html", records=records)


@medical_records.route("/medical-records/add", methods=["GET", "POST"])
@login_required
def record_add():
    patients = Patient.query.order_by(Patient.full_name).all()
    doctors = Doctor.query.order_by(Doctor.full_name).all()
    appointments = Appointment.query.order_by(
        Appointment.appointment_date.desc()
    ).all()

    if request.method == "POST":
        record_code = request.form.get("record_code", "").strip()
        patient_id_raw = request.form.get("patient_id", "").strip()
        doctor_id_raw = request.form.get("doctor_id", "").strip()
        appointment_id_raw = request.form.get("appointment_id", "").strip()
        diagnosis = request.form.get("diagnosis", "").strip()
        symptoms = request.form.get("symptoms", "").strip()
        treatment = request.form.get("treatment", "").strip()
        notes = request.form.get("notes", "").strip()

        if not all([record_code, patient_id_raw, doctor_id_raw, diagnosis]):
            flash("Please complete all required fields.", "danger")

        elif MedicalRecord.query.filter_by(record_code=record_code).first():
            flash("This medical record code already exists.", "danger")

        else:
            try:
                patient_id = int(patient_id_raw)
                doctor_id = int(doctor_id_raw)
                appointment_id = (
                    int(appointment_id_raw) if appointment_id_raw else None
                )

                if (
                    patient_id <= 0
                    or doctor_id <= 0
                    or (appointment_id is not None and appointment_id <= 0)
                ):
                    raise ValueError

            except ValueError:
                flash("Please select valid patient, doctor and appointment values.", "danger")

            else:
                patient = db.session.get(Patient, patient_id)
                doctor = db.session.get(Doctor, doctor_id)
                appointment = (
                    db.session.get(Appointment, appointment_id)
                    if appointment_id is not None else None
                )

                if not patient or not doctor:
                    flash("Please select a valid patient and doctor.", "danger")

                elif appointment_id is not None and not appointment:
                    flash("The selected appointment does not exist.", "danger")

                elif appointment and (
                    appointment.patient_id != patient.id
                    or appointment.doctor_id != doctor.id
                ):
                    flash(
                        "The selected appointment must belong to the selected patient and doctor.",
                        "danger"
                    )

                else:
                    record = MedicalRecord(
                        record_code=record_code,
                        patient_id=patient.id,
                        doctor_id=doctor.id,
                        appointment_id=appointment.id if appointment else None,
                        diagnosis=diagnosis,
                        symptoms=symptoms,
                        treatment=treatment,
                        notes=notes,
                        record_date=datetime.utcnow()
                    )

                    try:
                        db.session.add(record)
                        db.session.commit()
                        flash("Medical record added successfully.", "success")
                        return redirect(url_for("medical_records.record_list"))

                    except SQLAlchemyError:
                        db.session.rollback()
                        flash(
                            "The medical record could not be saved. Please check the information and try again.",
                            "danger"
                        )

    return render_template(
        "add_medical_record.html",
        patients=patients,
        doctors=doctors,
        appointments=appointments
    )
