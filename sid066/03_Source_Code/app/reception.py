"""Reception desk: patient registration, appointment booking and payments."""
import sqlite3
from datetime import date, timedelta

from flask import (Blueprint, flash, jsonify, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import generate_password_hash

from .db import get_db
from .utils import (MAX_BOOKING_DAYS, free_slots, login_required, parse_date,
                    roles_required, slot_is_free)

bp = Blueprint("reception", __name__, url_prefix="/reception")


def _next_code(db):
    row = db.execute("SELECT COUNT(*) AS n FROM patients").fetchone()
    return f"P-{date.today().year}-{row['n'] + 1:04d}"


# ------------------------------------------------------------------ patients
@bp.route("/patients")
@roles_required("receptionist", "admin")
def patients():
    q = (request.args.get("q") or "").strip()
    db = get_db()
    if q:
        rows = db.execute(
            "SELECT * FROM patients WHERE full_name LIKE ? OR patient_code LIKE ?"
            " OR phone LIKE ? ORDER BY id DESC",
            (f"%{q}%", f"%{q}%", f"%{q}%"),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
    return render_template("reception/patients.html", patients=rows, q=q)


@bp.route("/patients/new", methods=("GET", "POST"))
@roles_required("receptionist", "admin")
def patient_new():
    db = get_db()
    if request.method == "POST":
        form = request.form
        name = (form.get("full_name") or "").strip()
        phone = (form.get("phone") or "").strip()
        errors = []
        if not name:
            errors.append("Full name is required.")
        if not phone.isdigit() or len(phone) < 7:
            errors.append("A valid phone number is required.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("reception/patient_form.html", form=form, code=_next_code(db))

        code = _next_code(db)
        db.execute(
            "INSERT INTO patients (patient_code, full_name, date_of_birth, gender, blood_group,"
            " phone, address, emergency_contact) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (code, name, form.get("date_of_birth"), form.get("gender"),
             form.get("blood_group"), phone, form.get("address"),
             form.get("emergency_contact")),
        )
        patient_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]

        # optional patient portal account
        username = (form.get("username") or "").strip()
        if username:
            exists = db.execute("SELECT 1 FROM users WHERE lower(username) = lower(?)",
                                (username,)).fetchone()
            if exists:
                flash("Username already taken; the portal account was not created.", "warning")
            else:
                password = form.get("password") or "patient123"
                cur = db.execute(
                    "INSERT INTO users (username, password_hash, role, full_name, email, phone)"
                    " VALUES (?, ?, 'patient', ?, ?, ?)",
                    (username, generate_password_hash(password), name,
                     form.get("email"), phone),
                )
                db.execute("UPDATE patients SET user_id = ? WHERE id = ?",
                           (cur.lastrowid, patient_id))
                flash(f"Patient portal account '{username}' created.", "info")

        db.commit()
        flash(f"Patient {name} registered with code {code}.", "success")
        return redirect(url_for("reception.patient_detail", patient_id=patient_id))

    return render_template("reception/patient_form.html", form={}, code=_next_code(db))


@bp.route("/patients/<int:patient_id>")
@roles_required("receptionist", "admin", "doctor")
def patient_detail(patient_id):
    db = get_db()
    patient = db.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if patient is None:
        return render_template("error.html", code=404, message="Patient not found."), 404
    appointments = db.execute(
        "SELECT a.*, u.full_name AS doctor_name, dep.name AS department"
        " FROM appointments a JOIN doctors d ON d.id = a.doctor_id"
        " JOIN users u ON u.id = d.user_id JOIN departments dep ON dep.id = d.department_id"
        " WHERE a.patient_id = ? ORDER BY a.appointment_date DESC, a.time_slot DESC",
        (patient_id,),
    ).fetchall()
    records = db.execute(
        "SELECT r.*, u.full_name AS doctor_name FROM medical_records r"
        " JOIN doctors d ON d.id = r.doctor_id JOIN users u ON u.id = d.user_id"
        " WHERE r.patient_id = ? ORDER BY r.visit_date DESC", (patient_id,)
    ).fetchall()
    bills = db.execute(
        "SELECT * FROM bills WHERE patient_id = ? ORDER BY issued_at DESC", (patient_id,)
    ).fetchall()
    return render_template("shared/patient_detail.html", patient=patient,
                           appointments=appointments, records=records, bills=bills)


# -------------------------------------------------------------- appointments
@bp.route("/appointments")
@roles_required("receptionist", "admin")
def appointments():
    db = get_db()
    day = request.args.get("date") or date.today().isoformat()
    status = request.args.get("status") or "all"
    sql = (
        "SELECT a.*, p.full_name AS patient_name, p.patient_code, u.full_name AS doctor_name,"
        " dep.name AS department FROM appointments a"
        " JOIN patients p ON p.id = a.patient_id JOIN doctors d ON d.id = a.doctor_id"
        " JOIN users u ON u.id = d.user_id JOIN departments dep ON dep.id = d.department_id"
        " WHERE 1 = 1"
    )
    args = []
    if day != "all":
        sql += " AND a.appointment_date = ?"
        args.append(day)
    if status != "all":
        sql += " AND a.status = ?"
        args.append(status)
    sql += " ORDER BY a.appointment_date DESC, a.time_slot"
    rows = db.execute(sql, args).fetchall()
    return render_template("reception/appointments.html", appointments=rows, day=day,
                           status=status)


@bp.route("/appointments/new", methods=("GET", "POST"))
@roles_required("receptionist", "admin")
def appointment_new():
    db = get_db()
    patients = db.execute("SELECT * FROM patients ORDER BY full_name").fetchall()
    departments = db.execute("SELECT * FROM departments ORDER BY name").fetchall()
    doctors = db.execute(
        "SELECT d.*, u.full_name, dep.name AS department FROM doctors d"
        " JOIN users u ON u.id = d.user_id JOIN departments dep ON dep.id = d.department_id"
        " ORDER BY dep.name, u.full_name"
    ).fetchall()
    days = [date.today() + timedelta(days=i) for i in range(MAX_BOOKING_DAYS)]

    if request.method == "POST":
        form = request.form
        patient_id = form.get("patient_id")
        doctor_id = form.get("doctor_id")
        day = form.get("appointment_date")
        slot = form.get("time_slot")
        reason = (form.get("reason") or "").strip()

        error = None
        if not (patient_id and doctor_id and day and slot):
            error = "Patient, doctor, date and time are all required."
        elif parse_date(day) is None or parse_date(day) < date.today():
            error = "Please choose today or a future date."
        elif parse_date(day) > date.today() + timedelta(days=MAX_BOOKING_DAYS):
            error = f"Appointments can be booked at most {MAX_BOOKING_DAYS} days ahead."
        elif not slot_is_free(db, doctor_id, day, slot):
            error = "That time slot was just booked. Please pick another one."

        if error:
            flash(error, "danger")
            return render_template("reception/appointment_form.html", patients=patients,
                                   departments=departments, doctors=doctors, days=days,
                                   form=form)

        try:
            db.execute(
                "INSERT INTO appointments (patient_id, doctor_id, appointment_date, time_slot,"
                " reason, status, created_by) VALUES (?, ?, ?, ?, ?, 'Booked', ?)",
                (patient_id, doctor_id, day, slot, reason,
                 session.get("full_name", "receptionist")),
            )
        except sqlite3.IntegrityError:
            db.rollback()
            flash("That time slot is already taken for this doctor.", "danger")
            return render_template("reception/appointment_form.html", patients=patients,
                                   departments=departments, doctors=doctors, days=days,
                                   form=form)

        # notify the patient when they have a portal account
        patient = db.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if patient and patient["user_id"]:
            doc = db.execute("SELECT u.full_name FROM doctors d JOIN users u ON u.id = d.user_id"
                             " WHERE d.id = ?", (doctor_id,)).fetchone()
            db.execute("INSERT INTO notifications (user_id, message) VALUES (?, ?)",
                       (patient["user_id"],
                        f"Appointment confirmed with {doc['full_name']} on {day} at {slot}."))
        db.commit()
        flash("Appointment booked successfully.", "success")
        return redirect(url_for("reception.appointments", date=day))

    return render_template("reception/appointment_form.html", patients=patients,
                           departments=departments, doctors=doctors, days=days,
                           form=request.args)


@bp.route("/appointments/<int:appointment_id>/checkin", methods=("POST",))
@roles_required("receptionist", "admin")
def checkin(appointment_id):
    db = get_db()
    db.execute("UPDATE appointments SET status = 'Checked-In'"
               " WHERE id = ? AND status = 'Booked'", (appointment_id,))
    db.commit()
    flash("Patient checked in. The doctor can now see this patient in the queue.", "success")
    return redirect(request.referrer or url_for("reception.appointments"))


@bp.route("/appointments/<int:appointment_id>/cancel", methods=("POST",))
@roles_required("receptionist", "admin", "patient")
def cancel(appointment_id):
    db = get_db()
    row = db.execute("SELECT * FROM appointments WHERE id = ?", (appointment_id,)).fetchone()
    if row is None:
        return render_template("error.html", code=404, message="Appointment not found."), 404
    if session["role"] == "patient":
        patient = db.execute("SELECT id FROM patients WHERE user_id = ?",
                             (session["user_id"],)).fetchone()
        if not patient or patient["id"] != row["patient_id"]:
            return render_template("error.html", code=403,
                                   message="You can only cancel your own appointments."), 403
    if row["status"] in ("Completed", "Cancelled"):
        flash("This appointment can no longer be cancelled.", "warning")
    else:
        db.execute("UPDATE appointments SET status = 'Cancelled' WHERE id = ?", (appointment_id,))
        db.commit()
        flash("Appointment cancelled and the time slot is free again.", "success")
    return redirect(request.referrer or url_for("auth.dashboard"))


# --------------------------------------------------------------------- bills
@bp.route("/bills")
@roles_required("receptionist", "admin")
def bills():
    db = get_db()
    status = request.args.get("status") or "all"
    sql = ("SELECT b.*, p.full_name AS patient_name, p.patient_code FROM bills b"
           " JOIN patients p ON p.id = b.patient_id")
    args = []
    if status != "all":
        sql += " WHERE b.status = ?"
        args.append(status)
    sql += " ORDER BY b.issued_at DESC"
    rows = db.execute(sql, args).fetchall()
    return render_template("shared/bills.html", bills=rows, status=status)


@bp.route("/bills/<int:bill_id>")
@roles_required("receptionist", "admin", "patient")
def bill_detail(bill_id):
    db = get_db()
    bill = db.execute(
        "SELECT b.*, p.full_name AS patient_name, p.patient_code, p.id AS pid"
        " FROM bills b JOIN patients p ON p.id = b.patient_id WHERE b.id = ?", (bill_id,)
    ).fetchone()
    if bill is None:
        return render_template("error.html", code=404, message="Bill not found."), 404
    if session["role"] == "patient":
        owned = db.execute("SELECT id FROM patients WHERE user_id = ?",
                           (session["user_id"],)).fetchone()
        if not owned or owned["id"] != bill["pid"]:
            return render_template("error.html", code=403,
                                   message="You can only view your own bills."), 403
    items = db.execute("SELECT * FROM bill_items WHERE bill_id = ?", (bill_id,)).fetchall()
    return render_template("shared/bill_detail.html", bill=bill, items=items)


@bp.route("/bills/<int:bill_id>/pay", methods=("POST",))
@roles_required("receptionist", "admin", "patient")
def pay(bill_id):
    db = get_db()
    bill = db.execute(
        "SELECT b.*, p.user_id AS patient_user FROM bills b"
        " JOIN patients p ON p.id = b.patient_id WHERE b.id = ?", (bill_id,)
    ).fetchone()
    if bill is None:
        return render_template("error.html", code=404, message="Bill not found."), 404
    if session["role"] == "patient" and bill["patient_user"] != session["user_id"]:
        return render_template("error.html", code=403,
                               message="You can only pay your own bills."), 403

    if bill["status"] == "Paid":
        flash("This bill is already paid.", "info")
    else:
        db.execute("UPDATE bills SET status = 'Paid', paid_at = datetime('now', 'localtime'),"
                   " paid_by = ? WHERE id = ?", (session.get("full_name", "system"), bill_id))
        db.commit()
        flash(f"Payment of {bill['total_amount']:.2f} recorded. Receipt is ready.", "success")
    if session["role"] == "patient":
        return redirect(url_for("patient.bills"))
    return redirect(url_for("reception.bill_detail", bill_id=bill_id))


# ------------------------------------------------------------ availability API
@bp.route("/api/slots")
@login_required
def api_slots():
    """JSON list of free slots, used by the booking form (AJAX)."""
    db = get_db()
    doctor_id = request.args.get("doctor_id", type=int)
    day = request.args.get("date")
    if not doctor_id or parse_date(day) is None:
        return jsonify({"slots": [], "error": "doctor_id and date are required"}), 400
    return jsonify({"slots": free_slots(db, doctor_id, day)})
