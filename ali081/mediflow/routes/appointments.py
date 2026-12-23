from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Appointment, DoctorProfile, DoctorSlot, PatientProfile, User
from ..utils.time import utc_now_naive
from .auth import roles_required

bp = Blueprint("appointments", __name__, url_prefix="/appointments")


@bp.route("/", methods=["GET", "POST"])
@roles_required("patient", "doctor", "receptionist")
def index():
    role = current_user.role.name
    patient = (
        PatientProfile.query.filter_by(user_id=current_user.id).first()
        if role == "patient"
        else None
    )
    query = Appointment.query
    if role == "patient":
        query = query.filter_by(patient_id=patient.id if patient else -1)
    elif role == "doctor":
        query = query.join(DoctorProfile, Appointment.doctor_id == DoctorProfile.id).filter(
            DoctorProfile.user_id == current_user.id
        )
    error = None
    if request.method == "POST":
        if role not in ("patient", "receptionist"):
            abort(403)
        try:
            if role == "receptionist":
                patient = db.session.get(PatientProfile, request.form.get("patient_id", type=int))
            if not patient:
                raise ValueError("Create or select a patient profile first.")
            slot = (
                DoctorSlot.query.filter_by(id=request.form.get("slot_id", type=int))
                .with_for_update()
                .first()
            )
            if not slot or slot.starts_at <= utc_now_naive() or not slot.doctor.user.is_active:
                raise ValueError("Select an available future slot.")
            db.session.add(
                Appointment(
                    slot_id=slot.id,
                    patient_id=patient.id,
                    doctor_id=slot.doctor_id,
                    starts_at=slot.starts_at,
                    active_start=slot.starts_at,
                    status="booked",
                )
            )
            db.session.commit()
            flash("Appointment booked.", "success")
            return redirect(url_for("appointments.index"))
        except (ValueError, IntegrityError) as exc:
            db.session.rollback()
            error = (
                str(exc)
                if isinstance(exc, ValueError)
                else "This slot or patient time is already booked."
            )
    slots = (
        DoctorSlot.query.join(DoctorProfile)
        .join(User)
        .filter(
            User.is_active.is_(True),
            DoctorSlot.starts_at > utc_now_naive(),
            ~DoctorSlot.id.in_(
                db.select(Appointment.slot_id).where(Appointment.slot_id.is_not(None))
            ),
        )
        .order_by(DoctorSlot.starts_at)
        .all()
        if role in ("patient", "receptionist")
        else []
    )
    return render_template(
        "hospital/appointments.html",
        records=query.order_by(Appointment.starts_at.desc()).all(),
        slots=slots,
        patients=PatientProfile.query.order_by(PatientProfile.full_name).all()
        if role == "receptionist"
        else [],
        patient=patient,
        role=role,
        error=error,
    ), 400 if error else 200


@bp.post("/<int:appointment_id>/<action>")
@roles_required("patient", "receptionist")
def change(appointment_id, action):
    row = Appointment.query.filter_by(id=appointment_id).with_for_update().first_or_404()
    role = current_user.role.name
    if role == "patient" and row.patient.user_id != current_user.id:
        abort(403)
    if row.status != "booked":
        abort(409)
    if action == "cancel":
        if row.starts_at <= utc_now_naive():
            abort(409)
        row.status = "cancelled"
        row.slot_id = None
        row.active_start = None
    elif action == "check-in" and role == "receptionist":
        row.status = "checked_in"
    else:
        abort(403)
    db.session.commit()
    return redirect(url_for("appointments.index"))
