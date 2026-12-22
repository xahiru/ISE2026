
from datetime import datetime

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
from models import Patient, User


patients = Blueprint("patients", __name__)


# ==========================================
# DISPLAY AND SEARCH PATIENTS
# ==========================================

@patients.route("/patients")
@login_required
def patient_list():

    search = request.args.get("search", "").strip()

    query = Patient.query

    if search:
        query = query.filter(
            or_(
                Patient.patient_code.ilike(f"%{search}%"),
                Patient.full_name.ilike(f"%{search}%")
            )
        )

    all_patients = query.order_by(
        Patient.created_at.desc()
    ).all()

    accounted_patient_ids = {
        user.patient_id
        for user in User.query.filter(
            User.patient_id.isnot(None)
        ).all()
    }

    return render_template(
        "patients.html",
        patients=all_patients,
        search=search,
        accounted_patient_ids=accounted_patient_ids
    )


# ==========================================
# ADD NEW PATIENT
# ==========================================

@patients.route("/patients/add", methods=["GET", "POST"])
@login_required
def add_patient():

    if request.method == "POST":

        patient_code = request.form.get(
            "patient_code", ""
        ).strip()

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        gender = request.form.get(
            "gender", ""
        ).strip()

        date_of_birth = request.form.get(
            "date_of_birth", ""
        ).strip()

        phone = request.form.get(
            "phone", ""
        ).strip()

        address = request.form.get(
            "address", ""
        ).strip()

        if not all([
            patient_code,
            full_name,
            gender,
            phone
        ]):
            flash(
                "Please complete all required fields.",
                "danger"
            )
            return redirect(url_for("patients.add_patient"))

        existing_patient = Patient.query.filter_by(
            patient_code=patient_code
        ).first()

        if existing_patient:
            flash(
                "Patient ID already exists.",
                "danger"
            )
            return redirect(url_for("patients.add_patient"))

        dob = None

        if date_of_birth:
            try:
                dob = datetime.strptime(
                    date_of_birth,
                    "%Y-%m-%d"
                ).date()

            except ValueError:
                flash(
                    "Invalid date of birth.",
                    "danger"
                )
                return redirect(url_for("patients.add_patient"))

        new_patient = Patient(
            patient_code=patient_code,
            full_name=full_name,
            gender=gender,
            date_of_birth=dob,
            phone=phone,
            address=address
        )

        db.session.add(new_patient)
        db.session.commit()

        flash(
            "Patient registered successfully!",
            "success"
        )

        return redirect(
            url_for("patients.patient_list")
        )

    return render_template("add_patient.html")


# ==========================================
# EDIT / UPDATE PATIENT
# ==========================================

@patients.route(
    "/patients/edit/<int:patient_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_patient(patient_id):

    patient = db.session.get(Patient, patient_id)

    if patient is None:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients.patient_list"))

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        gender = request.form.get(
            "gender", ""
        ).strip()

        date_of_birth = request.form.get(
            "date_of_birth", ""
        ).strip()

        phone = request.form.get(
            "phone", ""
        ).strip()

        address = request.form.get(
            "address", ""
        ).strip()

        if not all([full_name, gender, phone]):
            flash(
                "Please complete all required fields.",
                "danger"
            )
            return redirect(
                url_for(
                    "patients.edit_patient",
                    patient_id=patient.id
                )
            )

        dob = None

        if date_of_birth:
            try:
                dob = datetime.strptime(
                    date_of_birth,
                    "%Y-%m-%d"
                ).date()

            except ValueError:
                flash(
                    "Invalid date of birth.",
                    "danger"
                )
                return redirect(
                    url_for(
                        "patients.edit_patient",
                        patient_id=patient.id
                    )
                )

        patient.full_name = full_name
        patient.gender = gender
        patient.date_of_birth = dob
        patient.phone = phone
        patient.address = address

        db.session.commit()

        flash(
            "Patient information updated successfully!",
            "success"
        )

        return redirect(
            url_for("patients.patient_list")
        )

    return render_template(
        "edit_patient.html",
        patient=patient
    )


# ==========================================
# CREATE LOGIN ACCOUNT FOR AN EXISTING PATIENT
# ==========================================

@patients.route(
    "/patients/<int:patient_id>/create-account",
    methods=["GET", "POST"]
)
@login_required
def create_patient_account(patient_id):

    patient = db.session.get(Patient, patient_id)

    if patient is None:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients.patient_list"))

    existing_account = User.query.filter_by(
        patient_id=patient.id
    ).first()

    if existing_account:
        flash("This patient already has a login account.", "info")
        return redirect(url_for("patients.patient_list"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Please enter a username and password.", "danger")
            return redirect(
                url_for(
                    "patients.create_patient_account",
                    patient_id=patient.id
                )
            )

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(
                url_for(
                    "patients.create_patient_account",
                    patient_id=patient.id
                )
            )

        if User.query.filter_by(username=username).first():
            flash("This username is already taken.", "danger")
            return redirect(
                url_for(
                    "patients.create_patient_account",
                    patient_id=patient.id
                )
            )

        internal_email = f"patient-{patient.id}@patient.local"

        if User.query.filter_by(email=internal_email).first():
            flash("Internal account email already exists. Contact support.", "danger")
            return redirect(url_for("patients.patient_list"))

        new_user = User(
            username=username,
            email=internal_email,
            role="Patient",
            patient_id=patient.id,
            is_active=True
        )

        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash(
            f"Login account created successfully for {patient.full_name}. "
            f"Username: {username}",
            "success"
        )

        return redirect(url_for("patients.patient_list"))

    suggested_username = (
        patient.full_name.strip().lower().replace(" ", ".")
    )

    return render_template(
        "create_patient_account.html",
        patient=patient,
        suggested_username=suggested_username
    )
