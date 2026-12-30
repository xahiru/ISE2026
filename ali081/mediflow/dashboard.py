"""Read-only, role-scoped dashboard metrics. No clinical content for staff."""

from datetime import datetime, time, timedelta

from sqlalchemy import func

from .extensions import db
from .models import (
    Appointment,
    Consultation,
    Department,
    DoctorProfile,
    Invoice,
    PatientProfile,
    Payment,
    User,
)
from .utils.time import clinic_to_utc_naive, clinic_today, utc_now_naive


def appointment_query(user):
    role = user.role.name
    q = Appointment.query
    if role == "patient":
        q = q.filter(
            Appointment.patient_id.in_(
                db.select(PatientProfile.id).where(PatientProfile.user_id == user.id)
            )
        )
    elif role == "doctor":
        q = q.filter(
            Appointment.doctor_id.in_(
                db.select(DoctorProfile.id).where(DoctorProfile.user_id == user.id)
            )
        )
    return q


def dashboard_data(user):
    role = user.role.name
    q = appointment_query(user)
    counts = dict(
        q.with_entities(Appointment.status, func.count(Appointment.id))
        .group_by(Appointment.status)
        .all()
    )
    statuses = [
        (s.replace("_", " ").title(), counts.get(s, 0))
        for s in ("booked", "checked_in", "completed", "cancelled")
    ]
    metrics = [
        ("Appointments", sum(counts.values()), "calendar"),
        ("Awaiting check-in", counts.get("booked", 0), "calendar"),
        ("Checked in", counts.get("checked_in", 0), "clipboard"),
        ("Completed", counts.get("completed", 0), "check"),
    ]
    if role == "administrator":
        metrics = [
            ("Accounts", User.query.count(), "users"),
            ("Patients", PatientProfile.query.count(), "user"),
            ("Departments", Department.query.count(), "building"),
            ("Doctor profiles", DoctorProfile.query.count(), "stethoscope"),
            ("Appointments", sum(counts.values()), "calendar"),
        ]
    if role in ("patient", "receptionist", "administrator"):
        inv = Invoice.query.join(Consultation).join(Appointment)
        if role == "patient":
            inv = inv.filter(
                Appointment.patient_id.in_(
                    db.select(PatientProfile.id).where(PatientProfile.user_id == user.id)
                )
            )
        unpaid = inv.filter(~Invoice.payment.has()).count()
        paid = inv.join(Payment).with_entities(func.coalesce(func.sum(Payment.amount), 0)).scalar()
        if role == "administrator":
            metrics.append(("Paid invoices", inv.filter(Invoice.payment.has()).count(), "check"))
        metrics += [
            ("Unpaid invoices", unpaid, "receipt"),
            ("Recorded payments (CNY)", f"{paid:.2f}", "receipt"),
        ]
    upcoming = (
        []
        if role == "administrator"
        else q.filter(
            Appointment.status.in_(["booked", "checked_in"]),
            Appointment.starts_at >= utc_now_naive(),
        )
        .order_by(Appointment.starts_at)
        .limit(5)
        .all()
    )
    return metrics, statuses, upcoming


def weekly_appointments(user):
    """Scheduled visit dates for today and the previous six clinic days."""
    q = appointment_query(user)
    today = clinic_today()
    result = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        start = clinic_to_utc_naive(datetime.combine(day, time.min))
        end = clinic_to_utc_naive(datetime.combine(day + timedelta(days=1), time.min))
        count = q.filter(Appointment.starts_at >= start, Appointment.starts_at < end).count()
        result.append((day.strftime("%m/%d"), count))
    return result


def administrator_overview(user):
    """Operational summaries only; never return clinical notes or patient identities."""
    if user.role.name != "administrator":
        return None
    departments = (
        db.session.query(Department.name, func.count(DoctorProfile.id))
        .outerjoin(DoctorProfile, DoctorProfile.department_id == Department.id)
        .group_by(Department.id, Department.name)
        .order_by(Department.name)
        .all()
    )
    paid_count = Payment.query.count()
    unpaid_count = Invoice.query.filter(~Invoice.payment.has()).count()
    outstanding = (
        Invoice.query.filter(~Invoice.payment.has())
        .with_entities(func.coalesce(func.sum(Invoice.amount), 0))
        .scalar()
    )
    recent = (
        db.session.query(
            Appointment.id,
            Appointment.starts_at,
            Appointment.status,
            Department.name.label("department"),
        )
        .join(DoctorProfile, Appointment.doctor_id == DoctorProfile.id)
        .join(Department, DoctorProfile.department_id == Department.id)
        .order_by(Appointment.created_at.desc(), Appointment.id.desc())
        .limit(6)
        .all()
    )
    # Payment timestamps are UTC; group by the clinic's local calendar dates.
    today = clinic_today()
    revenue = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        start = clinic_to_utc_naive(datetime.combine(day, time.min))
        end = clinic_to_utc_naive(datetime.combine(day + timedelta(days=1), time.min))
        amount = (
            Payment.query.filter(Payment.created_at >= start, Payment.created_at < end)
            .with_entities(func.coalesce(func.sum(Payment.amount), 0))
            .scalar()
        )
        revenue.append((day.strftime("%m/%d"), amount))
    return dict(
        departments=departments,
        paid=paid_count,
        unpaid=unpaid_count,
        outstanding=f"{outstanding:.2f}",
        recent=recent,
        revenue=revenue,
    )


def workspace_overview(user):
    """Return only visits already permitted by the existing role scope."""
    role = user.role.name
    q = appointment_query(user)
    if role in ("doctor", "receptionist"):
        return q.filter_by(status="checked_in").order_by(Appointment.starts_at).limit(8).all()
    if role == "patient":
        return (
            q.filter_by(status="completed").order_by(Appointment.starts_at.desc()).limit(5).all()
        )
    return []
