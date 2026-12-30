from datetime import datetime, timedelta

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from ..constants import APPOINTMENT_SLOT_MINUTES
from ..extensions import db
from ..models import (
    Appointment,
    Department,
    DoctorProfile,
    DoctorSlot,
    PatientProfile,
    Role,
    User,
)
from ..utils.time import clinic_to_utc_naive, utc_now_naive
from .auth import build_account, roles_required, validate_identity, validate_password

bp = Blueprint("hospital", __name__, url_prefix="/hospital")


def text_field(name, maximum, required=True):
    value = request.form.get(name, "").strip()
    if len(value) > maximum or (required and not value):
        raise ValueError(f"Invalid {name.replace('_', ' ')}.")
    return value


def save(obj):
    db.session.add(obj)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ValueError("Duplicate record or invalid relationship.") from None


def page(title, columns, rows, fields=(), error=None, status=200):
    return render_template(
        "hospital/list.html", title=title, columns=columns, rows=rows, fields=fields, error=error
    ), status


def field(name, label, options=None, kind="text", required=True):
    return dict(name=name, label=label, options=options, kind=kind, required=required)


@bp.route("/departments", methods=["GET", "POST"])
@roles_required("administrator")
def departments():
    error = None
    if request.method == "POST":
        try:
            save(
                Department(
                    name=text_field("name", 100), description=text_field("description", 255, False)
                )
            )
            return redirect(url_for("hospital.departments"))
        except ValueError as exc:
            error = str(exc)
    return page(
        "Departments",
        ["Name", "Description"],
        [(x.name, x.description) for x in Department.query.order_by(Department.name)],
        [field("name", "Department name"), field("description", "Description", required=False)],
        error,
        400 if error else 200,
    )


@bp.route("/doctors", methods=["GET", "POST"])
@roles_required("administrator", "receptionist", "patient", "doctor")
def doctors():
    admin = current_user.role.name == "administrator"
    error = None
    if request.method == "POST":
        if not admin:
            abort(403)
        try:
            user = (
                db.session.get(User, request.form.get("user_id", type=int))
                if request.form.get("user_id", type=int)
                else None
            )
            department = (
                db.session.get(Department, request.form.get("department_id", type=int))
                if request.form.get("department_id", type=int)
                else None
            )
            if not user or user.role.name != "doctor" or not user.is_active or not department:
                raise ValueError("Select an active doctor account and department.")
            save(
                DoctorProfile(
                    user=user, department=department, specialty=text_field("specialty", 100)
                )
            )
            return redirect(url_for("hospital.doctors"))
        except ValueError as exc:
            error = str(exc)
    fields = []
    if admin:
        users = User.query.join(Role).filter(Role.name == "doctor", User.is_active.is_(True)).all()
        used = {x.user_id for x in DoctorProfile.query.all()}
        fields = [
            field(
                "user_id",
                "Doctor account",
                [(u.id, u.full_name) for u in users if u.id not in used],
            ),
            field("department_id", "Department", [(d.id, d.name) for d in Department.query.all()]),
            field("specialty", "Specialty"),
        ]
    rows = [
        (x.user.full_name, x.department.name, x.specialty)
        for x in DoctorProfile.query.join(User).filter(User.is_active.is_(True)).all()
    ]
    return page(
        "Doctors",
        ["Doctor", "Department", "Specialty"],
        rows,
        fields,
        error,
        400 if error else 200,
    )


@bp.route("/patients", methods=["GET", "POST"])
@roles_required("receptionist")
def patients():
    error = None
    if request.method == "POST":
        try:
            save(
                PatientProfile(
                    full_name=text_field("full_name", 100), phone=text_field("phone", 40, False)
                )
            )
            return redirect(url_for("hospital.patients"))
        except ValueError as exc:
            error = str(exc)
    # Account-linked profiles are created by patients themselves; no staff linking by email.
    return page(
        "Patients",
        ["Patient ID", "Name", "Phone"],
        [(p.id, p.full_name, p.phone) for p in PatientProfile.query.order_by(PatientProfile.id)],
        [
            field("full_name", "Walk-in patient name"),
            field("phone", "Phone (optional)", required=False),
        ],
        error,
        400 if error else 200,
    )


@bp.route("/my-profile", methods=["GET", "POST"])
@roles_required("patient")
def my_profile():
    profile = PatientProfile.query.filter_by(user_id=current_user.id).one_or_none()
    error = None
    if request.method == "POST":
        try:
            phone = text_field("phone", 40, False)
            if profile is None:
                profile = PatientProfile(user_id=current_user.id, full_name=current_user.full_name)
            profile.phone = phone
            save(profile)
            return redirect(url_for("hospital.my_profile"))
        except ValueError as exc:
            error = str(exc)
    return page(
        "My patient profile",
        ["Name", "Phone"],
        [(profile.full_name, profile.phone)] if profile else [],
        [field("phone", "Phone (optional)", required=False)],
        error,
        400 if error else 200,
    )


@bp.route("/availability", methods=["GET", "POST"])
@roles_required("administrator", "doctor", "receptionist", "patient")
def availability():
    role = current_user.role.name
    doctors = DoctorProfile.query.join(User).filter(User.is_active.is_(True))
    if role == "doctor":
        doctors = doctors.filter(DoctorProfile.user_id == current_user.id)
    doctors = doctors.all()
    allowed = {d.id: d for d in doctors}
    now = utc_now_naive()
    error = None
    if request.method == "POST":
        if role not in ("administrator", "doctor"):
            abort(403)
        try:
            if request.form.get("action") == "remove":
                slot = (
                    DoctorSlot.query.filter_by(id=request.form.get("slot_id", type=int))
                    .with_for_update()
                    .first()
                )
                if not slot:
                    abort(404)
                if slot.doctor_id not in allowed:
                    abort(403)
                if slot.starts_at <= now or Appointment.query.filter_by(slot_id=slot.id).first():
                    raise ValueError("Only future unbooked slots can be removed.")
                db.session.delete(slot)
                db.session.commit()
            else:
                doctor_id = request.form.get("doctor_id", type=int)
                if doctor_id not in allowed:
                    abort(403)
                local = datetime.fromisoformat(text_field("starts_at", 16))
                end_text = text_field("ends_at", 16, False)
                end = (
                    datetime.fromisoformat(end_text)
                    if end_text
                    else local + timedelta(minutes=APPOINTMENT_SLOT_MINUTES)
                )
                for value in (local, end):
                    if (
                        value.tzinfo
                        or value.minute not in (0, 30)
                        or value.second
                        or value.microsecond
                    ):
                        raise ValueError("Choose 30-minute boundaries.")
                if not timedelta(0) < end - local <= timedelta(days=1):
                    raise ValueError("End must follow start, within 24 hours.")
                utc = clinic_to_utc_naive(local)
                if utc <= now:
                    raise ValueError("Choose a future time.")
                count = int((end - local).total_seconds() // (APPOINTMENT_SLOT_MINUTES * 60))
                db.session.add_all(
                    [
                        DoctorSlot(
                            doctor_id=doctor_id,
                            starts_at=utc + timedelta(minutes=APPOINTMENT_SLOT_MINUTES * i),
                        )
                        for i in range(count)
                    ]
                )
                db.session.commit()
                flash(f"{count} appointment slots created.", "success")
            return redirect(url_for("hospital.availability"))
        except (ValueError, IntegrityError) as exc:
            db.session.rollback()
            error = (
                str(exc)
                if isinstance(exc, ValueError)
                else "A slot already exists or is booked. No changes saved."
            )
    slots = (
        DoctorSlot.query.filter(DoctorSlot.doctor_id.in_(allowed), DoctorSlot.starts_at > now)
        .order_by(DoctorSlot.starts_at)
        .all()
    )
    occupied = {
        x.slot_id for x in Appointment.query.filter(Appointment.slot_id.is_not(None)).all()
    }
    return render_template(
        "hospital/availability.html",
        doctors=doctors,
        slots=slots,
        occupied=occupied,
        error=error,
        editable=role in ("administrator", "doctor"),
    ), 400 if error else 200


@bp.route("/staff", methods=["GET", "POST"])
@roles_required("administrator")
def staff():
    error = None

    if request.method == "POST":
        action = request.form.get("action", "create")

        if action == "create":
            try:
                name = text_field("full_name", 100)
                email = text_field("email", 120).lower()
                password = request.form.get("password", "")
                confirm_password = request.form.get("confirm_password", "")
                role_name = request.form.get("role", "")

                if password != confirm_password:
                    raise ValueError("Passwords do not match.")

                if role_name not in ("doctor", "receptionist"):
                    raise ValueError("Select a valid staff role.")

                user = build_account(name, email, password, role_name)
                db.session.add(user)

                if role_name == "doctor":
                    department_id = request.form.get("department_id", type=int)
                    department = (
                        db.session.get(Department, department_id) if department_id else None
                    )
                    specialty = text_field("specialty", 100)

                    if department is None:
                        raise ValueError("Select a valid department.")

                    db.session.add(
                        DoctorProfile(user=user, department=department, specialty=specialty)
                    )

                db.session.commit()
                flash("Staff account created successfully.", "success")
                return redirect(url_for("hospital.staff"))

            except ValueError as exc:
                db.session.rollback()
                error = str(exc)

            except IntegrityError:
                db.session.rollback()
                error = "Account could not be created. Check for duplicate details."

        elif action == "toggle":
            try:
                user_id = request.form.get("user_id", type=int)

                user = (
                    User.query.join(Role)
                    .filter(User.id == user_id, Role.name.in_(["doctor", "receptionist"]))
                    .with_for_update()
                    .one_or_none()
                )

                if user is None:
                    raise ValueError("Staff account not found.")

                user.is_active = not user.is_active
                db.session.commit()

                flash("Staff account status updated.", "success")
                return redirect(url_for("hospital.staff"))

            except ValueError as exc:
                db.session.rollback()
                error = str(exc)

        else:
            error = "Invalid staff management action."

    # Base query: doctors and receptionists only.
    base_query = User.query.join(Role).filter(Role.name.in_(["doctor", "receptionist"]))

    # Search and filters.
    search = request.args.get("q", "").strip()[:100]
    role_filter = request.args.get("role", "").strip()
    status_filter = request.args.get("status", "").strip()

    if role_filter not in ("", "doctor", "receptionist"):
        role_filter = ""

    if status_filter not in ("", "active", "inactive"):
        status_filter = ""

    directory_query = base_query

    if search:
        directory_query = directory_query.filter(
            or_(User.full_name.ilike(f"%{search}%"), User.email.ilike(f"%{search}%"))
        )

    if role_filter:
        directory_query = directory_query.filter(Role.name == role_filter)

    if status_filter == "active":
        directory_query = directory_query.filter(User.is_active.is_(True))
    elif status_filter == "inactive":
        directory_query = directory_query.filter(User.is_active.is_(False))

    staff_members = directory_query.order_by(User.full_name).all()

    departments = Department.query.order_by(Department.name).all()

    # Statistics always represent all staff, not just filtered results.
    doctor_count = base_query.filter(Role.name == "doctor").count()

    receptionist_count = base_query.filter(Role.name == "receptionist").count()

    active_count = base_query.filter(User.is_active.is_(True)).count()

    total_count = base_query.count()

    return render_template(
        "hospital/staff.html",
        title="Staff Management",
        staff_members=staff_members,
        departments=departments,
        doctor_count=doctor_count,
        receptionist_count=receptionist_count,
        active_count=active_count,
        total_count=total_count,
        search=search,
        role_filter=role_filter,
        status_filter=status_filter,
        error=error,
    ), 400 if error else 200


# View and edit staff information
@bp.route("/staff/<int:user_id>/edit", methods=["GET", "POST"])
@roles_required("administrator")
def edit_staff(user_id):
    member = (
        User.query.join(Role)
        .filter(User.id == user_id, Role.name.in_(["doctor", "receptionist"]))
        .first_or_404()
    )

    error = None

    if request.method == "POST":
        try:
            name = text_field("full_name", 100)
            email = text_field("email", 120).lower()

            # Reuse the existing account validation.
            validate_identity(name, email)

            duplicate = User.query.filter(User.email == email, User.id != member.id).first()

            if duplicate:
                raise ValueError("This email is already in use.")

            member.full_name = name
            member.email = email

            if member.role.name == "doctor":
                department_id = request.form.get("department_id", type=int)

                department = db.session.get(Department, department_id) if department_id else None

                specialty = text_field("specialty", 100)

                if department is None:
                    raise ValueError("Select a valid department.")

                profile = member.doctor_profile

                if profile is None:
                    profile = DoctorProfile(user=member)
                    db.session.add(profile)

                profile.department = department
                profile.specialty = specialty

            db.session.commit()

            flash("Staff information updated successfully.", "success")
            return redirect(url_for("hospital.staff"))

        except ValueError as exc:
            db.session.rollback()
            error = str(exc)

        except IntegrityError:
            db.session.rollback()
            error = "Unable to save changes. Check for duplicate details."

    departments = Department.query.order_by(Department.name).all()

    return render_template(
        "hospital/staff_edit.html", member=member, departments=departments, error=error
    ), 400 if error else 200


# Administrator resets a staff password
@bp.post("/staff/<int:user_id>/reset-password")
@roles_required("administrator")
def reset_staff_password(user_id):
    member = (
        User.query.join(Role)
        .filter(User.id == user_id, Role.name.in_(["doctor", "receptionist"]))
        .first_or_404()
    )

    password = request.form.get("password", "")
    confirm = request.form.get("confirm_password", "")

    if password != confirm:
        flash("Passwords do not match.", "error")

    else:
        try:
            validate_password(password)
            member.set_password(password)
            db.session.commit()
            flash("Staff password reset successfully.", "success")
        except ValueError as exc:
            flash(str(exc), "error")

    return redirect(url_for("hospital.edit_staff", user_id=member.id))
