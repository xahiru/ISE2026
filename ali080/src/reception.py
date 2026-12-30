"""Receptionist screens: register patients, manage appointments for patients, billing.

Requirements covered: FR-05, FR-06, FR-07, FR-08, FR-09, FR-10, FR-11, FR-12,
FR-19, FR-20, FR-22, NFR-02.   Use cases: UC-01 Register Patient, UC-03 Generate and Pay Bill.
"""
from datetime import date, datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import payment_service
from appointments import (can_change, date_limits, list_doctors, parse_date, slot_lookup,
                          try_book, try_cancel, try_reschedule)
from auth import role_required
from billing import BILL_SQL, get_bill, parse_money
from db import get_db

bp = Blueprint("reception", __name__, url_prefix="/reception")

GENDERS = ("Male", "Female", "Other")


def get_patient(db, patient_id):
    patient = db.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if patient is None:
        abort(404)
    return patient


def validate_patient_form(form):
    """Shared by registration and editing. Returns (cleaned values, list of errors)."""
    v = {k: form.get(k, "").strip() for k in ("full_name", "date_of_birth", "gender", "phone", "address")}
    errors = []
    if not v["full_name"]:
        errors.append("Full name is required.")
    if not v["phone"]:
        errors.append("Phone number is required.")
    if v["gender"] not in GENDERS:
        errors.append("Please choose a gender.")
    try:
        if datetime.strptime(v["date_of_birth"], "%Y-%m-%d").date() > date.today():
            errors.append("Date of birth cannot be in the future.")
    except ValueError:
        errors.append("Please enter a valid date of birth.")
    return v, errors


# ---------- home ----------
@bp.route("/")
@role_required("receptionist")
def home():
    db = get_db()
    todays = db.execute(
        "SELECT a.id, a.time_slot, a.status, p.id AS patient_id, p.full_name AS patient, "
        "d.full_name AS doctor FROM appointments a "
        "JOIN patients p ON p.id = a.patient_id JOIN doctors d ON d.id = a.doctor_id "
        "WHERE a.appt_date = ? AND a.status != 'cancelled' ORDER BY a.time_slot, d.full_name",
        (date.today().isoformat(),)).fetchall()
    unpaid = db.execute("SELECT COUNT(*) AS n, COALESCE(SUM(amount), 0) AS total "
                        "FROM bills WHERE status = 'unpaid'").fetchone()
    return render_template("reception_home.html", todays=todays, unpaid=unpaid)


# ---------- FR-07: search patients ----------
@bp.route("/patients")
@role_required("receptionist")
def patients():
    db = get_db()
    q = request.args.get("q", "").strip()
    if q:
        patient_id = int(q) if q.isdigit() else -1
        rows = db.execute("SELECT * FROM patients WHERE id = ? OR full_name LIKE ? OR phone LIKE ? "
                          "ORDER BY full_name", (patient_id, f"%{q}%", f"%{q}%")).fetchall()
    else:
        rows = db.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 10").fetchall()
    return render_template("reception_patients.html", q=q, rows=rows)


# ---------- FR-05, FR-06: register a patient (UC-01) ----------
@bp.route("/patients/new", methods=("GET", "POST"))
@role_required("receptionist")
def new_patient():
    duplicate = None
    if request.method == "POST":
        values, errors = validate_patient_form(request.form)
        db = get_db()
        if not errors and not request.form.get("force"):               # UC-01 alt 4b
            duplicate = db.execute("SELECT id FROM patients WHERE full_name = ? AND phone = ?",
                                   (values["full_name"], values["phone"])).fetchone()
            if duplicate:
                flash("A patient with the same name and phone already exists.", "error")
        if not errors and duplicate is None:
            patient_id = db.execute(
                "INSERT INTO patients (full_name, date_of_birth, gender, phone, address) "
                "VALUES (?, ?, ?, ?, ?)",
                (values["full_name"], values["date_of_birth"], values["gender"],
                 values["phone"], values["address"])).lastrowid
            db.commit()
            flash(f"Patient registered. Patient ID: {patient_id}", "success")
            return redirect(url_for("reception.patient_detail", patient_id=patient_id))
        for message in errors:
            flash(message, "error")
    return render_template("patient_new.html", form=request.form, duplicate=duplicate,
                           genders=GENDERS)


# ---------- patient detail, FR-08 edit ----------
@bp.route("/patients/<int:patient_id>")
@role_required("receptionist")
def patient_detail(patient_id):
    db = get_db()
    patient = get_patient(db, patient_id)
    appointments = db.execute(
        "SELECT a.id, a.appt_date, a.time_slot, a.status, d.full_name AS doctor "
        "FROM appointments a JOIN doctors d ON d.id = a.doctor_id WHERE a.patient_id = ? "
        "ORDER BY a.appt_date DESC, a.time_slot DESC", (patient_id,)).fetchall()
    bills = db.execute(BILL_SQL + "WHERE a.patient_id = ? ORDER BY a.appt_date DESC",
                       (patient_id,)).fetchall()
    return render_template("reception_patient.html", patient=patient, genders=GENDERS,
                           appointments=appointments, bills=bills, today=date.today().isoformat())


@bp.route("/patients/<int:patient_id>/edit", methods=("POST",))
@role_required("receptionist")
def edit_patient(patient_id):
    db = get_db()
    get_patient(db, patient_id)
    values, errors = validate_patient_form(request.form)
    if errors:
        for message in errors:
            flash(message, "error")
    else:
        db.execute("UPDATE patients SET full_name = ?, date_of_birth = ?, gender = ?, phone = ?, "
                   "address = ? WHERE id = ?",
                   (values["full_name"], values["date_of_birth"], values["gender"],
                    values["phone"], values["address"], patient_id))
        db.commit()
        flash("Patient details updated.", "success")
    return redirect(url_for("reception.patient_detail", patient_id=patient_id))


# ---------- FR-09, FR-10: book for a patient ----------
@bp.route("/patients/<int:patient_id>/book", methods=("GET", "POST"))
@role_required("receptionist")
def book(patient_id):
    db = get_db()
    patient = get_patient(db, patient_id)

    if request.method == "POST":
        appt_date = parse_date(request.form.get("date"))
        doctor, error = try_book(db, patient_id, request.form.get("doctor_id", type=int),
                                 appt_date, request.form.get("slot", ""))
        if error:
            flash(error, "error")
            if doctor is None or appt_date is None:
                return redirect(url_for("reception.book", patient_id=patient_id))
            return redirect(url_for("reception.book", patient_id=patient_id,
                                    doctor_id=doctor["id"], date=appt_date.isoformat()))
        flash(f"Appointment booked with {doctor['full_name']} on {appt_date.isoformat()} "
              f"at {request.form['slot']}.", "success")
        return redirect(url_for("reception.patient_detail", patient_id=patient_id))

    date_text = request.args.get("date", "")
    doctor, _, slots, error = slot_lookup(db, request.args.get("doctor_id", type=int), date_text)
    if error:
        flash(error, "error")
    min_date, max_date = date_limits()
    return render_template("book.html", doctors=list_doctors(db), doctor=doctor, date_text=date_text,
                           slots=slots, min_date=min_date, max_date=max_date, for_patient=patient,
                           back_url=url_for("reception.patient_detail", patient_id=patient_id))


def appointment_or_404(db, appt_id):
    appt = db.execute(
        "SELECT a.*, d.full_name AS doctor, d.specialty, p.full_name AS patient "
        "FROM appointments a JOIN doctors d ON d.id = a.doctor_id "
        "JOIN patients p ON p.id = a.patient_id WHERE a.id = ?", (appt_id,)).fetchone()
    if appt is None:
        abort(404)
    return appt


# ---------- FR-11, FR-12: cancel / reschedule for a patient ----------
@bp.route("/appointments/<int:appt_id>/cancel", methods=("POST",))
@role_required("receptionist")
def cancel(appt_id):
    db = get_db()
    appt = appointment_or_404(db, appt_id)
    error = try_cancel(db, appt)
    flash(error or "Appointment cancelled.", "error" if error else "success")
    return redirect(url_for("reception.patient_detail", patient_id=appt["patient_id"]))


@bp.route("/appointments/<int:appt_id>/reschedule", methods=("GET", "POST"))
@role_required("receptionist")
def reschedule(appt_id):
    db = get_db()
    appt = appointment_or_404(db, appt_id)
    back = url_for("reception.patient_detail", patient_id=appt["patient_id"])
    if not can_change(appt):
        flash("Only upcoming booked appointments can be rescheduled.", "error")
        return redirect(back)

    if request.method == "POST":
        appt_date = parse_date(request.form.get("date"))
        error = try_reschedule(db, appt, appt_date, request.form.get("slot", ""))
        if error:
            flash(error, "error")
            return redirect(url_for("reception.reschedule", appt_id=appt_id,
                                    **({"date": appt_date.isoformat()} if appt_date else {})))
        flash(f"Appointment moved to {appt_date.isoformat()} at {request.form['slot']}.", "success")
        return redirect(back)

    date_text = request.args.get("date", "")
    _, _, slots, error = slot_lookup(db, appt["doctor_id"], date_text)
    if error:
        flash(error, "error")
    min_date, max_date = date_limits()
    return render_template("reschedule.html", appt=appt, date_text=date_text, slots=slots,
                           min_date=min_date, max_date=max_date, back_url=back)


# ---------- billing (UC-03) ----------
@bp.route("/bills")
@role_required("receptionist")
def bills():
    db = get_db()
    status = request.args.get("status", "unpaid")
    if status not in ("unpaid", "paid", "all"):
        status = "unpaid"
    sql = BILL_SQL + ("" if status == "all" else "WHERE b.status = ? ") + "ORDER BY a.appt_date DESC, b.id DESC"
    rows = db.execute(sql, () if status == "all" else (status,)).fetchall()
    return render_template("reception_bills.html", rows=rows, status=status)


def bill_or_404(db, bill_id):
    bill = get_bill(db, bill_id)
    if bill is None:
        abort(404)
    return bill


@bp.route("/bills/<int:bill_id>")
@role_required("receptionist")
def bill_detail(bill_id):
    bill = bill_or_404(get_db(), bill_id)
    return render_template("bill_detail.html", bill=bill, methods=payment_service.METHODS)


@bp.route("/bills/<int:bill_id>/edit", methods=("POST",))
@role_required("receptionist")
def bill_edit(bill_id):
    """UC-03 alt 2a: enter or correct the fee and other charges before paying."""
    db = get_db()
    bill = bill_or_404(db, bill_id)
    if bill["status"] == "paid":
        flash("A paid bill cannot be changed.", "error")
    else:
        fee = parse_money(request.form.get("consultation_fee"))
        other = parse_money(request.form.get("other_charges") or "0")
        if fee is None or other is None:
            flash("Please enter valid amounts (0 or more).", "error")
        else:
            db.execute("UPDATE bills SET consultation_fee = ?, other_charges = ?, other_note = ?, "
                       "amount = ? WHERE id = ?",
                       (fee, other, request.form.get("other_note", "").strip(), round(fee + other, 2), bill_id))
            db.commit()
            flash("Bill updated.", "success")
    return redirect(url_for("reception.bill_detail", bill_id=bill_id))


@bp.route("/bills/<int:bill_id>/pay", methods=("POST",))
@role_required("receptionist")
def bill_pay(bill_id):
    """UC-03 steps 3-6: send the payment to the (simulated) payment service."""
    db = get_db()
    bill = bill_or_404(db, bill_id)
    if bill["status"] == "paid":
        flash("This bill is already paid.", "error")
    elif bill["amount"] <= 0:                                           # alt 2a
        flash("Enter the consultation fee before taking payment.", "error")
    else:
        method = request.form.get("method", "")
        ok, reference, message = payment_service.process_payment(bill["amount"], method)
        if ok:                                                          # step 6
            db.execute("UPDATE bills SET status = 'paid', payment_method = ?, payment_reference = ?, "
                       "paid_at = ? WHERE id = ?",
                       (method, reference, datetime.now().strftime("%Y-%m-%d %H:%M"), bill_id))
            db.commit()
            flash(f"Payment accepted. Reference {reference}.", "success")
        else:                                                           # alt 5a: bill stays unpaid
            flash(message, "error")
    return redirect(url_for("reception.bill_detail", bill_id=bill_id))


@bp.route("/bills/<int:bill_id>/print")
@role_required("receptionist")
def bill_print(bill_id):
    """FR-22: a printable bill or receipt."""
    return render_template("bill_print.html", bill=bill_or_404(get_db(), bill_id),
                           back_url=url_for("reception.bill_detail", bill_id=bill_id),
                           methods=payment_service.METHODS)
