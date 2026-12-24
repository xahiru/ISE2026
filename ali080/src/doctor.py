"""Doctor screens: daily appointments, patient search, patient history, consultation.

Requirements covered: FR-07, FR-13, FR-14, FR-15, FR-17, FR-24, NFR-02.
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from auth import role_required
from billing import create_bill
from clinical import age_from_dob, get_records, log_access
from db import get_db

bp = Blueprint("doctor", __name__)

PRESCRIPTION_ROWS = 4


def current_doctor():
    """The doctor record that belongs to the logged-in user."""
    doctor = get_db().execute("SELECT * FROM doctors WHERE user_id = ?", (g.user["id"],)).fetchone()
    if doctor is None:
        abort(403)
    return doctor


# ---------- FR-13: the doctor's day ----------
@bp.route("/doctor")
@role_required("doctor")
def home():
    db = get_db()
    doctor = current_doctor()
    today = date.today()
    base = ("SELECT a.id, a.appt_date, a.time_slot, a.status, p.id AS patient_id, "
            "p.full_name AS patient FROM appointments a JOIN patients p ON p.id = a.patient_id "
            "WHERE a.doctor_id = ? ")
    todays = db.execute(base + "AND a.appt_date = ? AND a.status IN ('booked', 'completed') "
                        "ORDER BY a.time_slot", (doctor["id"], today.isoformat())).fetchall()
    upcoming = db.execute(base + "AND a.appt_date > ? AND a.appt_date <= ? AND a.status = 'booked' "
                          "ORDER BY a.appt_date, a.time_slot",
                          (doctor["id"], today.isoformat(),
                           (today + timedelta(days=14)).isoformat())).fetchall()
    # earlier booked visits that were never recorded
    overdue = db.execute(base + "AND a.appt_date < ? AND a.status = 'booked' "
                         "ORDER BY a.appt_date DESC, a.time_slot",
                         (doctor["id"], today.isoformat())).fetchall()
    return render_template("doctor_home.html", doctor=doctor, todays=todays,
                           upcoming=upcoming, overdue=overdue)


# ---------- FR-07: search patients ----------
@bp.route("/patients")
@role_required("doctor")
def patients():
    q = request.args.get("q", "").strip()
    rows = None
    if q:
        db = get_db()
        patient_id = int(q) if q.isdigit() else -1
        rows = db.execute("SELECT * FROM patients WHERE id = ? OR full_name LIKE ? ORDER BY full_name",
                          (patient_id, f"%{q}%")).fetchall()
    return render_template("patients.html", q=q, rows=rows)


# ---------- FR-15, FR-24: full medical history ----------
@bp.route("/patients/<int:patient_id>")
@role_required("doctor")
def patient_history(patient_id):
    db = get_db()
    patient = db.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if patient is None:
        abort(404)
    log_access(db, g.user["id"], "VIEW_RECORD", patient_id)
    db.commit()
    return render_template("patient_history.html", patient=patient,
                           age=age_from_dob(patient["date_of_birth"]),
                           records=get_records(db, patient_id))


# ---------- FR-14, FR-17: consultation ----------
@bp.route("/doctor/visit/<int:appt_id>", methods=("GET", "POST"))
@role_required("doctor")
def visit(appt_id):
    db = get_db()
    doctor = current_doctor()
    appt = db.execute(
        "SELECT a.*, p.full_name, p.date_of_birth, p.gender, p.phone FROM appointments a "
        "JOIN patients p ON p.id = a.patient_id WHERE a.id = ? AND a.doctor_id = ?",
        (appt_id, doctor["id"])).fetchone()
    if appt is None:
        abort(404)                                     # not this doctor's appointment
    if appt["status"] != "booked":
        flash("This visit has already been recorded or was cancelled.", "error")
        return redirect(url_for("doctor.home"))
    if appt["appt_date"] > date.today().isoformat():
        flash("This appointment is in the future. You can record it on the day of the visit.", "error")
        return redirect(url_for("doctor.home"))

    if request.method == "POST":
        diagnosis = request.form.get("diagnosis", "").strip()
        notes = request.form.get("notes", "").strip()
        errors, medicines = [], []
        if not diagnosis:
            errors.append("Diagnosis is required.")
        for i in range(1, PRESCRIPTION_ROWS + 1):
            med = request.form.get(f"med_{i}", "").strip()
            dose = request.form.get(f"dose_{i}", "").strip()
            dur = request.form.get(f"dur_{i}", "").strip()
            if med or dose or dur:
                if not (med and dose and dur):
                    errors.append(f"Prescription line {i}: medicine, dosage and duration are all required.")
                else:
                    medicines.append((med, dose, dur))

        if not errors:
            record_id = db.execute(
                "INSERT INTO medical_records (appointment_id, patient_id, doctor_id, diagnosis, notes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (appt["id"], appt["patient_id"], doctor["id"], diagnosis, notes,
                 datetime.now().strftime("%Y-%m-%d %H:%M"))).lastrowid
            for med, dose, dur in medicines:
                db.execute("INSERT INTO prescriptions (record_id, medicine, dosage, duration) "
                           "VALUES (?, ?, ?, ?)", (record_id, med, dose, dur))
            db.execute("UPDATE appointments SET status = 'completed' WHERE id = ?", (appt["id"],))
            create_bill(db, appt["id"], doctor["consultation_fee"])       # FR-19
            log_access(db, g.user["id"], "CREATE_RECORD", appt["patient_id"])
            db.commit()                                # everything is saved together
            flash("Visit recorded.", "success")
            return redirect(url_for("doctor.home"))
        for message in errors:
            flash(message, "error")

    return render_template("visit.html", appt=appt, age=age_from_dob(appt["date_of_birth"]),
                           previous=get_records(db, appt["patient_id"])[:3],
                           rows=range(1, PRESCRIPTION_ROWS + 1), form=request.form)
