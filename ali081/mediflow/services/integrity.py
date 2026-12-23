"""Read-only consistency checks for the academic hospital workflow."""

from sqlalchemy import func, or_, select

from ..constants import ROLES
from ..extensions import db
from ..models import (
    Appointment,
    Consultation,
    DoctorProfile,
    DoctorSlot,
    Invoice,
    PatientProfile,
    Payment,
    Role,
    User,
)


def integrity_counts():
    a, c, i, p, s = Appointment, Consultation, Invoice, Payment, DoctorSlot
    checks = {
        "unknown account roles": select(User.id).join(Role).where(~Role.name.in_(ROLES)),
        "doctor profile role mismatch": select(DoctorProfile.id)
        .join(User)
        .join(Role)
        .where(Role.name != "doctor"),
        "patient profile role mismatch": select(PatientProfile.id)
        .join(User)
        .join(Role)
        .where(Role.name != "patient"),
        "unknown appointment statuses": select(a.id).where(
            ~a.status.in_(["booked", "checked_in", "completed", "cancelled"])
        ),
        "active appointment slot mismatch": select(a.id)
        .outerjoin(s, a.slot_id == s.id)
        .where(
            a.status.in_(["booked", "checked_in", "completed"]),
            or_(
                s.id.is_(None),
                a.active_start.is_(None),
                a.active_start != a.starts_at,
                a.doctor_id != s.doctor_id,
                a.starts_at != s.starts_at,
            ),
        ),
        "cancelled appointment still reserves a slot": select(a.id).where(
            a.status == "cancelled", or_(a.slot_id.is_not(None), a.active_start.is_not(None))
        ),
        "completed appointment without consultation": select(a.id)
        .outerjoin(c, c.appointment_id == a.id)
        .where(a.status == "completed", c.id.is_(None)),
        "consultation without completed appointment": select(c.id)
        .join(a, c.appointment_id == a.id)
        .where(a.status != "completed"),
        "consultation without invoice": select(c.id)
        .outerjoin(i, i.consultation_id == c.id)
        .where(i.id.is_(None)),
        "invalid invoice amount or currency": select(i.id).where(
            or_(i.amount <= 0, i.currency != "CNY")
        ),
        "payment amount mismatch": select(p.id)
        .join(i, p.invoice_id == i.id)
        .where(p.amount != i.amount),
    }
    return {
        label: db.session.scalar(select(func.count()).select_from(query.subquery()))
        for label, query in checks.items()
    }
