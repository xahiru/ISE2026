"""Patient portal: own appointments, prescriptions, bills and profile."""
import sqlite3
from datetime import date, timedelta

from flask import (Blueprint, flash, redirect, render_template, request, session,
                   url_for)

from .db import get_db
from .utils import MAX_BOOKING_DAYS, parse_date, roles_required, slot_is_free

bp = Blueprint("patient", __name__, url_prefix="/patient")


def me(db):
    return db.execute("SELECT * FROM patients WHERE user_id = ?",
                      (session["user_id"],)).fetchone()


@bp.route("/appointments")
@roles_required("patient")
def appointments():
    db = get_db()
    patient = me(db)
    rows = db.execute(
        "SELECT a.*, u.full_name AS doctor_name, dep.name AS department, d.room"
        " FROM appointments a JOIN doctors d ON d.id = a.doctor_id"
        " JOIN users u ON u.id = d.user_id JOIN departments dep ON dep.id = d.department_id"
        " WHERE a.patient_id = ? ORDER BY a.appointment_date DESC, a.time_slot",
        (patient["id"],)).fetchall()
    return render_template("patient/appointments.html", appointments=rows, today=date.today().isoformat())


@bp.route("/appointments/new", methods=("GET", "POST"))
@roles_required("patient")
def appointment_new():
    db = get_db()
    patient = me(db)
    departments = db.execute("SELECT * FROM departments ORDER BY name").fetchall()
    doctors = db.execute(
        "SELECT d.*, u.full_name, dep.name AS department FROM doctors d"
        " JOIN users u ON u.id = d.user_id JOIN departments dep ON dep.id = d.department_id"
        " ORDER BY dep.name, u.full_name").fetchall()
    days = [date.today() + timedelta(days=i) for i in range(MAX_BOOKING_DAYS)]

    if request.method == "POST":
        form = request.form
        doctor_id = form.get("doctor_id")
        day = form.get("appointment_date")
        slot = form.get("time_slot")
        reason = (form.get("reason") or "").strip()

        if not (doctor_id and day and slot):
            flash("Please choose a doctor, a date and a time slot.", "danger")
        elif parse_date(day) is None or not (date.today() <= parse_date(day) <=
                                            date.today() + timedelta(days=MAX_BOOKING_DAYS)):
            flash(f"Choose a date between today and {MAX_BOOKING_DAYS} days from today.", "danger")
        elif not slot_is_free(db, doctor_id, day, slot):
            flash("Sorry, that slot has just been taken. Please pick another one.", "warning")
        else:
            try:
                db.execute(
                    "INSERT INTO appointments (patient_id, doctor_id, appointment_date,"
                    " time_slot, reason, status, created_by) VALUES (?, ?, ?, ?, ?,"
                    " 'Booked', 'patient')",
                    (patient["id"], doctor_id, day, slot, reason))
                db.execute("INSERT INTO notifications (user_id, message) VALUES (?, ?)",
                           (session["user_id"],
                            f"Your appointment on {day} at {slot} was booked successfully."))
                db.commit()
                flash("Appointment booked. Please arrive 10 minutes early.", "success")
                return redirect(url_for("patient.appointments"))
            except sqlite3.IntegrityError:
                db.rollback()
                flash("That slot was taken a second ago. Please choose another one.", "warning")

    return render_template("patient/book.html", departments=departments, doctors=doctors,
                           days=days, form=request.form)


@bp.route("/prescriptions")
@roles_required("patient")
def prescriptions():
    db = get_db()
    patient = me(db)
    records = db.execute(
        "SELECT r.*, u.full_name AS doctor_name FROM medical_records r"
        " JOIN doctors d ON d.id = r.doctor_id JOIN users u ON u.id = d.user_id"
        " WHERE r.patient_id = ? ORDER BY r.visit_date DESC", (patient["id"],)).fetchall()
    details = []
    for r in records:
        pres = db.execute(
            "SELECT pi.*, m.name AS medicine_name, m.unit FROM prescription_items pi"
            " JOIN prescriptions p ON p.id = pi.prescription_id"
            " JOIN medicines m ON m.id = pi.medicine_id WHERE p.record_id = ?",
            (r["id"],)).fetchall()
        instructions = db.execute(
            "SELECT instructions FROM prescriptions WHERE record_id = ?", (r["id"],)
        ).fetchone()
        details.append({"record": r, "medicines": pres,
                        "instructions": instructions["instructions"] if instructions else None})
    return render_template("patient/prescriptions.html", details=details)


@bp.route("/bills")
@roles_required("patient")
def bills():
    db = get_db()
    patient = me(db)
    rows = db.execute("SELECT * FROM bills WHERE patient_id = ? ORDER BY issued_at DESC",
                      (patient["id"],)).fetchall()
    return render_template("patient/bills.html", bills=rows)


@bp.route("/bills/<int:bill_id>")
@roles_required("patient")
def bill_detail(bill_id):
    db = get_db()
    patient = me(db)
    bill = db.execute("SELECT * FROM bills WHERE id = ? AND patient_id = ?",
                      (bill_id, patient["id"])).fetchone()
    if bill is None:
        return render_template("error.html", code=404, message="Bill not found."), 404
    items = db.execute("SELECT * FROM bill_items WHERE bill_id = ?", (bill_id,)).fetchall()
    return render_template("patient/bill_detail.html", bill=bill, items=items)


@bp.route("/bills/<int:bill_id>/pay", methods=("POST",))
@roles_required("patient")
def pay(bill_id):
    db = get_db()
    patient = me(db)
    bill = db.execute("SELECT * FROM bills WHERE id = ? AND patient_id = ?",
                      (bill_id, patient["id"])).fetchone()
    if bill is None:
        return render_template("error.html", code=404, message="Bill not found."), 404
    if bill["status"] == "Paid":
        flash("This bill has already been paid.", "info")
    else:
        db.execute("UPDATE bills SET status = 'Paid',"
                   " paid_at = datetime('now', 'localtime'), paid_by = ? WHERE id = ?",
                   (f"patient:{session['full_name']}", bill_id))
        db.commit()
        flash("Simulated card payment accepted. Thank you!", "success")
    return redirect(url_for("patient.bill_detail", bill_id=bill_id))


@bp.route("/profile", methods=("GET", "POST"))
@roles_required("patient")
def profile():
    db = get_db()
    patient = me(db)
    if request.method == "POST":
        db.execute("UPDATE patients SET phone = ?, address = ?, emergency_contact = ?"
                   " WHERE id = ?",
                   (request.form.get("phone"), request.form.get("address"),
                    request.form.get("emergency_contact"), patient["id"]))
        db.commit()
        flash("Contact details updated.", "success")
        return redirect(url_for("patient.profile"))
    return render_template("patient/profile.html", patient=patient)
