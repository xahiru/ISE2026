
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import login_required
from sqlalchemy import or_

from extensions import db
from models import Doctor, Department


doctors = Blueprint("doctors", __name__)


# ==========================================
# DOCTOR LIST AND SEARCH
# ==========================================

@doctors.route("/doctors")
@login_required
def doctor_list():

    search = request.args.get("search", "").strip()

    query = Doctor.query

    if search:
        query = query.filter(
            or_(
                Doctor.doctor_code.ilike(f"%{search}%"),
                Doctor.full_name.ilike(f"%{search}%"),
                Doctor.specialization.ilike(f"%{search}%")
            )
        )

    all_doctors = query.order_by(
        Doctor.created_at.desc()
    ).all()

    return render_template(
        "doctors.html",
        doctors=all_doctors,
        search=search
    )


# ==========================================
# ADD NEW DOCTOR
# ==========================================

@doctors.route("/doctors/add", methods=["GET", "POST"])
@login_required
def add_doctor():

    departments = Department.query.order_by(
        Department.department_name
    ).all()

    if request.method == "POST":

        doctor_code = request.form.get(
            "doctor_code", ""
        ).strip()

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        specialization = request.form.get(
            "specialization", ""
        ).strip()

        phone = request.form.get(
            "phone", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        department_id = request.form.get(
            "department_id", ""
        ).strip()

        if not all([
            doctor_code,
            full_name,
            specialization,
            phone,
            email,
            department_id
        ]):
            flash(
                "Please complete all required fields.",
                "danger"
            )

            return redirect(url_for("doctors.add_doctor"))

        if Doctor.query.filter_by(
            doctor_code=doctor_code
        ).first():

            flash("Doctor ID already exists.", "danger")

            return redirect(url_for("doctors.add_doctor"))

        if Doctor.query.filter_by(
            email=email
        ).first():

            flash("Doctor email already exists.", "danger")

            return redirect(url_for("doctors.add_doctor"))

        department = db.session.get(
            Department, department_id
        )

        if department is None:
            flash("Please select a valid department.", "danger")
            return redirect(url_for("doctors.add_doctor"))

        new_doctor = Doctor(
            doctor_code=doctor_code,
            full_name=full_name,
            specialization=specialization,
            phone=phone,
            email=email,
            department_id=department.id
        )

        db.session.add(new_doctor)
        db.session.commit()

        flash(
            "Doctor added successfully!",
            "success"
        )

        return redirect(url_for("doctors.doctor_list"))

    return render_template(
        "add_doctor.html",
        departments=departments
    )


# ==========================================
# EDIT DOCTOR
# ==========================================

@doctors.route(
    "/doctors/edit/<int:doctor_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_doctor(doctor_id):

    doctor = db.session.get(Doctor, doctor_id)

    if doctor is None:
        flash("Doctor not found.", "danger")
        return redirect(url_for("doctors.doctor_list"))

    departments = Department.query.order_by(
        Department.department_name
    ).all()

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        specialization = request.form.get(
            "specialization", ""
        ).strip()

        phone = request.form.get(
            "phone", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        department_id = request.form.get(
            "department_id", ""
        ).strip()

        if not all([
            full_name,
            specialization,
            phone,
            email,
            department_id
        ]):
            flash("Please complete all required fields.", "danger")
            return redirect(
                url_for(
                    "doctors.edit_doctor",
                    doctor_id=doctor.id
                )
            )

        existing_email = Doctor.query.filter(
            Doctor.email == email,
            Doctor.id != doctor.id
        ).first()

        if existing_email:
            flash("This email is already registered.", "danger")
            return redirect(
                url_for(
                    "doctors.edit_doctor",
                    doctor_id=doctor.id
                )
            )

        department = db.session.get(
            Department, department_id
        )

        if department is None:
            flash("Please select a valid department.", "danger")
            return redirect(
                url_for(
                    "doctors.edit_doctor",
                    doctor_id=doctor.id
                )
            )

        doctor.full_name = full_name
        doctor.specialization = specialization
        doctor.phone = phone
        doctor.email = email
        doctor.department_id = department.id

        db.session.commit()

        flash(
            "Doctor information updated successfully!",
            "success"
        )

        return redirect(url_for("doctors.doctor_list"))

    return render_template(
        "edit_doctor.html",
        doctor=doctor,
        departments=departments
    )
