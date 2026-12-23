"""Clinical records are restricted to the assigned doctor and owning patient."""

from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import (
    Appointment,
    Consultation,
    DoctorProfile,
    Invoice,
    PatientProfile,
    Prescription,
)
from .auth import roles_required

bp = Blueprint("clinical", __name__, url_prefix="/clinical")


def scoped_appointments():
    q = Appointment.query
    if current_user.role.name == "doctor":
        return q.filter(
            Appointment.doctor_id.in_(
                db.select(DoctorProfile.id).where(DoctorProfile.user_id == current_user.id)
            )
        )
    return q.filter(
        Appointment.patient_id.in_(
            db.select(PatientProfile.id).where(PatientProfile.user_id == current_user.id)
        )
    )


@bp.get("/")
@roles_required("doctor", "patient")
def index():
    statuses = ["checked_in", "completed"] if current_user.role.name == "doctor" else ["completed"]
    rows = (
        scoped_appointments()
        .filter(Appointment.status.in_(statuses))
        .order_by(Appointment.starts_at.desc())
        .all()
    )
    records = {
        c.appointment_id: c
        for c in Consultation.query.filter(
            Consultation.appointment_id.in_([a.id for a in rows])
        ).all()
    }
    return render_template("clinical/index.html", rows=rows, records=records)


@bp.route("/<int:appointment_id>", methods=["GET", "POST"])
@roles_required("doctor", "patient")
def detail(appointment_id):
    doctor = current_user.role.name == "doctor"
    if request.method == "POST" and not doctor:
        abort(403)
    q = scoped_appointments().filter_by(id=appointment_id)
    row = (q.with_for_update() if request.method == "POST" else q).first_or_404()
    record = Consultation.query.filter_by(appointment_id=row.id).one_or_none()
    if not doctor and (row.status != "completed" or record is None):
        abort(404)
    editable = doctor and row.status == "checked_in" and record is None
    error = None
    if request.method == "POST":
        if not editable:
            abort(409)
        try:
            symptoms = request.form.get("symptoms", "").strip()
            diagnosis = request.form.get("diagnosis", "").strip()
            notes = request.form.get("notes", "").strip()
            if (
                not symptoms
                or not diagnosis
                or any(len(v) > 4000 for v in (symptoms, diagnosis, notes))
            ):
                raise ValueError(
                    "Symptoms and diagnosis are required. Each clinical field allows up to 4000 characters."
                )
            meds = request.form.getlist("medication")
            directions = request.form.getlist("instructions")
            if len(meds) != len(directions) or len(meds) > 5:
                raise ValueError("Enter up to five complete prescription entries.")
            entries = []
            for med, instruction in zip(meds, directions):
                med, instruction = med.strip(), instruction.strip()
                if not med and not instruction:
                    continue
                if not med or not instruction or len(med) > 160 or len(instruction) > 500:
                    raise ValueError(
                        "Each prescription needs a medication name (up to 160 characters) and instructions (up to 500)."
                    )
                entries.append(Prescription(medication=med, instructions=instruction))
            record = Consultation(
                appointment_id=row.id,
                symptoms=symptoms,
                diagnosis=diagnosis,
                notes=notes,
                prescriptions=entries,
            )
            db.session.add(record)
            db.session.flush()
            db.session.add(
                Invoice(consultation_id=record.id, amount=Decimal("100.00"), currency="CNY")
            )
            row.status = "completed"
            db.session.commit()
            flash("Consultation saved. Appointment completed.", "success")
            return redirect(url_for("clinical.detail", appointment_id=row.id))
        except (ValueError, IntegrityError) as exc:
            db.session.rollback()
            record = None
            error = (
                str(exc)
                if isinstance(exc, ValueError)
                else "This consultation could not be saved. Refresh and try again."
            )
    return render_template(
        "clinical/detail.html", appointment=row, record=record, editable=editable, error=error
    ), 400 if error else 200
