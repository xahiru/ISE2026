from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import Prescription, Patient, Doctor, MedicalRecord


prescriptions = Blueprint("prescriptions", __name__)


@prescriptions.route("/prescriptions")
@login_required
def prescription_list():
    records = Prescription.query.order_by(
        Prescription.prescription_date.desc()
    ).all()

    return render_template("prescriptions.html", prescriptions=records)


@prescriptions.route("/prescriptions/add", methods=["GET", "POST"])
@login_required
def prescription_add():
    patients = Patient.query.order_by(Patient.full_name).all()
    doctors = Doctor.query.order_by(Doctor.full_name).all()
    medical_records = MedicalRecord.query.order_by(
        MedicalRecord.record_date.desc()
    ).all()

    if request.method == "POST":
        code = request.form.get("prescription_code", "").strip()
        patient_id_raw = request.form.get("patient_id", "").strip()
        doctor_id_raw = request.form.get("doctor_id", "").strip()
        medical_record_id_raw = request.form.get("medical_record_id", "").strip()
        medicine = request.form.get("medicine_name", "").strip()
        dosage = request.form.get("dosage", "").strip()
        frequency = request.form.get("frequency", "").strip()
        duration = request.form.get("duration", "").strip()
        instructions = request.form.get("instructions", "").strip()

        if not all([
            code, patient_id_raw, doctor_id_raw,
            medicine, dosage, frequency, duration
        ]):
            flash("Please complete all required fields.", "danger")

        elif Prescription.query.filter_by(prescription_code=code).first():
            flash("Prescription code already exists.", "danger")

        else:
            try:
                patient_id = int(patient_id_raw)
                doctor_id = int(doctor_id_raw)
                medical_record_id = (
                    int(medical_record_id_raw)
                    if medical_record_id_raw else None
                )

                if (
                    patient_id <= 0
                    or doctor_id <= 0
                    or (
                        medical_record_id is not None
                        and medical_record_id <= 0
                    )
                ):
                    raise ValueError

            except ValueError:
                flash("Please select valid patient, doctor and medical record values.", "danger")

            else:
                patient = db.session.get(Patient, patient_id)
                doctor = db.session.get(Doctor, doctor_id)
                medical_record = (
                    db.session.get(MedicalRecord, medical_record_id)
                    if medical_record_id is not None else None
                )

                if not patient or not doctor:
                    flash("Please select a valid patient and doctor.", "danger")

                elif medical_record_id is not None and not medical_record:
                    flash("Selected medical record does not exist.", "danger")

                elif medical_record and (
                    medical_record.patient_id != patient.id
                    or medical_record.doctor_id != doctor.id
                ):
                    flash(
                        "The medical record must belong to the selected patient and doctor.",
                        "danger"
                    )

                else:
                    prescription = Prescription(
                        prescription_code=code,
                        patient_id=patient.id,
                        doctor_id=doctor.id,
                        medical_record_id=(
                            medical_record.id if medical_record else None
                        ),
                        medicine_name=medicine,
                        dosage=dosage,
                        frequency=frequency,
                        duration=duration,
                        instructions=instructions,
                        prescription_date=datetime.utcnow()
                    )

                    try:
                        db.session.add(prescription)
                        db.session.commit()
                        flash("Prescription saved successfully.", "success")
                        return redirect(
                            url_for("prescriptions.prescription_list")
                        )

                    except SQLAlchemyError:
                        db.session.rollback()
                        flash(
                            "The prescription could not be saved. Please check the information and try again.",
                            "danger"
                        )

    return render_template(
        "add_prescription.html",
        patients=patients,
        doctors=doctors,
        medical_records=medical_records
    )
