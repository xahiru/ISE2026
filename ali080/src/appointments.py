"""Doctors and appointments.

Requirements covered: FR-09, FR-10, FR-11, FR-12, FR-30, FR-31, FR-33, NFR-12.
Follows the activity diagram and sequence diagram "Patient Books Appointment".
The try_* functions are shared by the patient screens (here) and the receptionist screens.
"""
import sqlite3
from datetime import date, datetime, timedelta

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, url_for)

from auth import role_required
from db import get_db
from patient import current_patient

bp = Blueprint("appointments", __name__)

# 30-minute slots, with a lunch break from 12:00 to 13:00
SLOTS = ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
         "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30"]
MAX_DAYS_AHEAD = 60
TAKEN = "Sorry, that slot was just taken. Please choose another."


# ---------- helpers ----------
def parse_date(text):
    """Return a valid booking date (not past, within 60 days) or None."""
    try:
        d = datetime.strptime(text or "", "%Y-%m-%d").date()
    except ValueError:
        return None
    today = date.today()
    if d < today or d > today + timedelta(days=MAX_DAYS_AHEAD):
        return None
    return d


def free_slots(db, doctor_id, appt_date):
    """Sequence diagram steps 8-10: which slots are still free for this doctor and date."""
    booked = {row["time_slot"] for row in db.execute(
        "SELECT time_slot FROM appointments "
        "WHERE doctor_id = ? AND appt_date = ? AND status = 'booked'",
        (doctor_id, appt_date.isoformat()))}
    slots = [s for s in SLOTS if s not in booked]
    if appt_date == date.today():                    # today: hide times already gone
        now = datetime.now().strftime("%H:%M")
        slots = [s for s in slots if s > now]
    return slots


def get_doctor(db, doctor_id):
    """A doctor with an 'active' flag (deactivated accounts cannot be booked)."""
    return db.execute(
        "SELECT d.*, COALESCE(u.is_active, 1) AS active FROM doctors d "
        "LEFT JOIN users u ON u.id = d.user_id WHERE d.id = ?", (doctor_id,)).fetchone()


ACTIVE_DOCTORS = ("SELECT d.* FROM doctors d LEFT JOIN users u ON u.id = d.user_id "
                  "WHERE COALESCE(u.is_active, 1) = 1 ")


def list_doctors(db, specialty=""):
    """Doctors that patients may browse and book (FR-30)."""
    if specialty:
        return db.execute(ACTIVE_DOCTORS + "AND d.specialty = ? ORDER BY d.full_name", (specialty,)).fetchall()
    return db.execute(ACTIVE_DOCTORS + "ORDER BY d.specialty, d.full_name").fetchall()


def list_specialties(db):
    return [r["specialty"] for r in db.execute(
        ACTIVE_DOCTORS.replace("SELECT d.*", "SELECT DISTINCT d.specialty") + "ORDER BY d.specialty")]


def date_limits():
    today = date.today()
    return today.isoformat(), (today + timedelta(days=MAX_DAYS_AHEAD)).isoformat()


def slot_lookup(db, doctor_id, date_text):
    """GET step of booking/rescheduling. Returns (doctor, date, free slots or None, error or None)."""
    doctor = get_doctor(db, doctor_id) if doctor_id else None
    appt_date = parse_date(date_text) if date_text else None
    slots, error = None, None
    if doctor and date_text:
        if appt_date is None:
            error = f"Please choose a date from today up to {MAX_DAYS_AHEAD} days ahead."
        else:
            slots = free_slots(db, doctor["id"], appt_date)
    return doctor, appt_date, slots, error


def try_book(db, patient_id, doctor_id, appt_date, slot):
    """Book a slot. Returns (doctor, error message or None)."""
    doctor = get_doctor(db, doctor_id) if doctor_id else None
    if doctor is None or not doctor["active"] or appt_date is None or slot not in SLOTS:
        return doctor, "Please choose a doctor, a valid date and a time slot."
    if slot not in free_slots(db, doctor["id"], appt_date):        # sequence step 17: still free?
        return doctor, TAKEN
    try:
        db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot, status) "
                   "VALUES (?, ?, ?, ?, 'booked')",
                   (patient_id, doctor["id"], appt_date.isoformat(), slot))
        db.commit()
    except sqlite3.IntegrityError:                   # two people clicked at the same moment
        db.rollback()
        return doctor, TAKEN
    return doctor, None


def try_cancel(db, appt):
    """FR-11. Returns an error message or None."""
    if appt["status"] != "booked" or appt["appt_date"] < date.today().isoformat():
        return "Only upcoming booked appointments can be cancelled."
    db.execute("UPDATE appointments SET status = 'cancelled' WHERE id = ?", (appt["id"],))
    db.commit()                                      # the slot is free again
    return None


def try_reschedule(db, appt, appt_date, slot):
    """FR-12. Returns an error message or None."""
    if appt_date is None or slot not in SLOTS:
        return "Please choose a valid date and time slot."
    if slot not in free_slots(db, appt["doctor_id"], appt_date):
        return "Sorry, that slot is not available. Please choose another."
    try:
        db.execute("UPDATE appointments SET appt_date = ?, time_slot = ? WHERE id = ?",
                   (appt_date.isoformat(), slot, appt["id"]))
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return TAKEN
    return None


def can_change(appt):
    return appt["status"] == "booked" and appt["appt_date"] >= date.today().isoformat()


def own_appointment(db, appt_id, patient_id):
    """FR-33: a patient can only reach their own appointments."""
    row = db.execute(
        "SELECT a.*, d.full_name AS doctor, d.specialty FROM appointments a "
        "JOIN doctors d ON d.id = a.doctor_id WHERE a.id = ? AND a.patient_id = ?",
        (appt_id, patient_id)).fetchone()
    if row is None:
        abort(404)
    return row


# ---------- FR-30: browse doctors ----------
@bp.route("/doctors")
@role_required("patient")
def doctors():
    db = get_db()
    specialty = request.args.get("specialty", "").strip()
    return render_template("doctors.html", doctors=list_doctors(db, specialty),
                           specialties=list_specialties(db), selected=specialty)


# ---------- FR-09, FR-10: book an appointment ----------
@bp.route("/appointments/book", methods=("GET", "POST"))
@role_required("patient")
def book():
    db = get_db()
    patient = current_patient()

    if request.method == "POST":                      # steps 15-24: confirm the chosen slot
        doctor_id = request.form.get("doctor_id", type=int)
        appt_date = parse_date(request.form.get("date"))
        slot = request.form.get("slot", "")
        doctor, error = try_book(db, patient["id"], doctor_id, appt_date, slot)
        if error:
            flash(error, "error")
            if doctor is None or appt_date is None:
                return redirect(url_for("appointments.book"))
            return redirect(url_for("appointments.book", doctor_id=doctor["id"],
                                    date=appt_date.isoformat()))
        flash(f"Appointment confirmed with {doctor['full_name']} on "
              f"{appt_date.isoformat()} at {slot}.", "success")
        return redirect(url_for("appointments.my_appointments"))

    # GET: steps 7-14 - choose doctor and date, then see free slots
    date_text = request.args.get("date", "")
    doctor, _, slots, error = slot_lookup(db, request.args.get("doctor_id", type=int), date_text)
    if error:
        flash(error, "error")
    min_date, max_date = date_limits()
    return render_template("book.html", doctors=list_doctors(db), doctor=doctor, date_text=date_text,
                           slots=slots, min_date=min_date, max_date=max_date, for_patient=None)


# ---------- appointment list ----------
@bp.route("/appointments")
@role_required("patient")
def my_appointments():
    db = get_db()
    patient = current_patient()
    rows = db.execute(
        "SELECT a.id, a.appt_date, a.time_slot, a.status, d.full_name AS doctor, d.specialty "
        "FROM appointments a JOIN doctors d ON d.id = a.doctor_id "
        "WHERE a.patient_id = ? ORDER BY a.appt_date DESC, a.time_slot DESC",
        (patient["id"],)).fetchall()
    today = date.today().isoformat()
    upcoming = sorted([r for r in rows if r["status"] == "booked" and r["appt_date"] >= today],
                      key=lambda r: (r["appt_date"], r["time_slot"]))
    history = [r for r in rows if r not in upcoming]
    return render_template("my_appointments.html", upcoming=upcoming, history=history)


# ---------- FR-11 / FR-31: cancel ----------
@bp.route("/appointments/<int:appt_id>/cancel", methods=("POST",))
@role_required("patient")
def cancel(appt_id):
    db = get_db()
    appt = own_appointment(db, appt_id, current_patient()["id"])
    error = try_cancel(db, appt)
    flash(error or "Appointment cancelled.", "error" if error else "success")
    return redirect(url_for("appointments.my_appointments"))


# ---------- FR-12 / FR-31: reschedule ----------
@bp.route("/appointments/<int:appt_id>/reschedule", methods=("GET", "POST"))
@role_required("patient")
def reschedule(appt_id):
    db = get_db()
    appt = own_appointment(db, appt_id, current_patient()["id"])
    if not can_change(appt):
        flash("Only upcoming booked appointments can be rescheduled.", "error")
        return redirect(url_for("appointments.my_appointments"))

    if request.method == "POST":
        appt_date = parse_date(request.form.get("date"))
        error = try_reschedule(db, appt, appt_date, request.form.get("slot", ""))
        if error:
            flash(error, "error")
            return redirect(url_for("appointments.reschedule", appt_id=appt_id,
                                    **({"date": appt_date.isoformat()} if appt_date else {})))
        flash(f"Appointment moved to {appt_date.isoformat()} at {request.form['slot']}.", "success")
        return redirect(url_for("appointments.my_appointments"))

    date_text = request.args.get("date", "")
    _, _, slots, error = slot_lookup(db, appt["doctor_id"], date_text)
    if error:
        flash(error, "error")
    min_date, max_date = date_limits()
    return render_template("reschedule.html", appt=appt, date_text=date_text, slots=slots,
                           min_date=min_date, max_date=max_date,
                           back_url=url_for("appointments.my_appointments"))
