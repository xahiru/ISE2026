"""Patient portal: dashboard and profile.

Requirements covered: FR-28, FR-29, FR-33.
FR-33: every query below is filtered by the logged-in patient's own ID,
so a patient can never see another patient's data.
"""
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from auth import role_required
from billing import BILL_SQL, get_bill
from clinical import get_records
from db import get_db

bp = Blueprint("patient", __name__)


def current_patient():
    """The patient record that belongs to the logged-in user."""
    return get_db().execute(
        "SELECT * FROM patients WHERE user_id = ?", (g.user["id"],)
    ).fetchone()


@bp.route("/dashboard")
@role_required("patient")
def dashboard():
    """UC-05: upcoming appointments, recent prescriptions, unpaid bills."""
    db = get_db()
    patient = current_patient()
    pid = patient["id"]

    appointments = db.execute(
        "SELECT a.id, a.appt_date, a.time_slot, d.full_name AS doctor, d.specialty "
        "FROM appointments a JOIN doctors d ON d.id = a.doctor_id "
        "WHERE a.patient_id = ? AND a.status = 'booked' AND a.appt_date >= ? "
        "ORDER BY a.appt_date, a.time_slot",
        (pid, date.today().isoformat()),
    ).fetchall()

    prescriptions = db.execute(
        "SELECT p.medicine, p.dosage, p.duration, r.created_at, d.full_name AS doctor "
        "FROM prescriptions p "
        "JOIN medical_records r ON r.id = p.record_id "
        "JOIN doctors d ON d.id = r.doctor_id "
        "WHERE r.patient_id = ? ORDER BY r.created_at DESC LIMIT 5",
        (pid,),
    ).fetchall()

    bills = db.execute(
        "SELECT b.id, b.amount, a.appt_date, d.full_name AS doctor "
        "FROM bills b "
        "JOIN appointments a ON a.id = b.appointment_id "
        "JOIN doctors d ON d.id = a.doctor_id "
        "WHERE a.patient_id = ? AND b.status = 'unpaid' ORDER BY a.appt_date",
        (pid,),
    ).fetchall()

    return render_template("dashboard.html", patient=patient,
                           appointments=appointments, prescriptions=prescriptions, bills=bills)


@bp.route("/profile", methods=("GET", "POST"))
@role_required("patient")
def profile():
    """FR-29: view and edit own contact details."""
    patient = current_patient()
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        if not full_name or not phone:
            flash("Name and phone number are required.", "error")
        else:
            db = get_db()
            db.execute("UPDATE patients SET full_name = ?, phone = ?, address = ? WHERE id = ?",
                       (full_name, phone, address, patient["id"]))
            db.commit()
            flash("Profile updated.", "success")
            return redirect(url_for("patient.profile"))
    return render_template("profile.html", patient=patient)


@bp.route("/records")
@role_required("patient")
def records():
    """FR-16: the patient's own medical records (read-only)."""
    return render_template("records.html", records=get_records(get_db(), current_patient()["id"]))


@bp.route("/prescriptions")
@role_required("patient")
def prescriptions():
    """FR-18: the patient's own prescriptions (read-only)."""
    rows = get_db().execute(
        "SELECT p.medicine, p.dosage, p.duration, r.created_at, d.full_name AS doctor "
        "FROM prescriptions p JOIN medical_records r ON r.id = p.record_id "
        "JOIN doctors d ON d.id = r.doctor_id WHERE r.patient_id = ? "
        "ORDER BY r.created_at DESC, p.id", (current_patient()["id"],)).fetchall()
    return render_template("prescriptions.html", rows=rows)


@bp.route("/bills")
@role_required("patient")
def bills():
    """FR-21: the patient's own bills and payment status."""
    rows = get_db().execute(BILL_SQL + "WHERE a.patient_id = ? ORDER BY a.appt_date DESC, b.id DESC",
                            (current_patient()["id"],)).fetchall()
    return render_template("my_bills.html", rows=rows)


@bp.route("/bills/<int:bill_id>")
@role_required("patient")
def bill_view(bill_id):
    """FR-21 / FR-22 / FR-33: one of my own bills, printable."""
    bill = get_bill(get_db(), bill_id, current_patient()["id"])
    if bill is None:
        abort(404)
    return render_template("bill_print.html", bill=bill, back_url=url_for("patient.bills"),
                           methods={"cash": "Cash", "card": "Card"})
