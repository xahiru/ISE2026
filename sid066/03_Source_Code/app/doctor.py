"""Doctor workspace: daily queue, consultation, prescriptions and history."""
from datetime import date

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   session, url_for)

from .db import get_db
from .utils import roles_required

bp = Blueprint("doctor", __name__, url_prefix="/doctor")


def current_doctor(db):
    return db.execute("SELECT * FROM doctors WHERE user_id = ?",
                      (session["user_id"],)).fetchone()


@bp.route("/queue")
@roles_required("doctor")
def queue():
    db = get_db()
    doctor = current_doctor(db)
    if doctor is None:
        abort(403)
    day = request.args.get("date") or date.today().isoformat()
    rows = db.execute(
        "SELECT a.*, p.full_name AS patient_name, p.patient_code, p.gender, p.date_of_birth,"
        " p.blood_group FROM appointments a JOIN patients p ON p.id = a.patient_id"
        " WHERE a.doctor_id = ? AND a.appointment_date = ?"
        " AND a.status IN ('Booked', 'Checked-In', 'Completed')"
        " ORDER BY a.time_slot", (doctor["id"], day)
    ).fetchall()
    return render_template("doctor/queue.html", doctor=doctor, appointments=rows, day=day)


@bp.route("/consult/<int:appointment_id>", methods=("GET", "POST"))
@roles_required("doctor")
def consult(appointment_id):
    db = get_db()
    doctor = current_doctor(db)
    appt = db.execute(
        "SELECT a.*, p.full_name AS patient_name, p.patient_code, p.gender, p.date_of_birth,"
        " p.blood_group, p.phone FROM appointments a JOIN patients p ON p.id = a.patient_id"
        " WHERE a.id = ? AND a.doctor_id = ?", (appointment_id, doctor["id"])
    ).fetchone()
    if appt is None:
        return render_template("error.html", code=404,
                               message="Appointment not found in your list."), 404
    if appt["status"] == "Completed":
        flash("This visit is already completed. You can read it in the patient history.", "info")
        return redirect(url_for("doctor.patient_history", patient_id=appt["patient_id"]))

    medicines = db.execute("SELECT * FROM medicines ORDER BY name").fetchall()
    history = db.execute(
        "SELECT r.*, u.full_name AS doctor_name FROM medical_records r"
        " JOIN doctors d ON d.id = r.doctor_id JOIN users u ON u.id = d.user_id"
        " WHERE r.patient_id = ? ORDER BY r.visit_date DESC LIMIT 3", (appt["patient_id"],)
    ).fetchall()

    if request.method == "POST":
        form = request.form
        diagnosis = (form.get("diagnosis") or "").strip()
        if not diagnosis:
            flash("Diagnosis is required before the visit can be completed.", "danger")
            return render_template("doctor/consult.html", appt=appt, medicines=medicines,
                                   history=history, form=form)

        db.execute("UPDATE appointments SET status = 'Completed' WHERE id = ?", (appt["id"],))
        db.execute(
            "INSERT INTO medical_records (appointment_id, patient_id, doctor_id, visit_date,"
            " diagnosis, notes, follow_up_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (appt["id"], appt["patient_id"], doctor["id"], date.today().isoformat(),
             diagnosis, form.get("notes"), form.get("follow_up_date") or None),
        )
        record_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]

        # ---- prescription lines ----
        items = []
        for med_id, dosage, frequency, days, qty in zip(
                form.getlist("medicine_id[]"), form.getlist("dosage[]"),
                form.getlist("frequency[]"), form.getlist("duration_days[]"),
                form.getlist("quantity[]")):
            if not med_id:
                continue
            qty = max(int(qty or 1), 1)
            med = db.execute("SELECT * FROM medicines WHERE id = ?", (med_id,)).fetchone()
            if med is None:
                continue
            items.append((med, int(med_id), dosage or "-", frequency or "-",
                          int(days or 1), qty))

        bill_id = None
        if items:
            db.execute("INSERT INTO prescriptions (record_id, instructions) VALUES (?, ?)",
                       (record_id, form.get("instructions")))
            pres_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            for med, med_id, dosage, frequency, days, qty in items:
                db.execute(
                    "INSERT INTO prescription_items (prescription_id, medicine_id, dosage,"
                    " frequency, duration_days, quantity) VALUES (?, ?, ?, ?, ?, ?)",
                    (pres_id, med_id, dosage, frequency, days, qty))
                db.execute("UPDATE medicines SET stock = MAX(stock - ?, 0) WHERE id = ?",
                           (qty, med_id))

        # ---- bill: consultation + medicines ----
        medicine_total = round(
            sum(med["unit_price"] * qty for med, _, _, _, _, qty in items), 2)

        db.execute(
            "INSERT INTO bills (patient_id, appointment_id, consultation_fee, medicine_total,"
            " total_amount, status) VALUES (?, ?, ?, ?, ?, 'Unpaid')",
            (appt["patient_id"], appt["id"], doctor["consultation_fee"], medicine_total,
             round(doctor["consultation_fee"] + medicine_total, 2)))
        bill_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        db.execute("INSERT INTO bill_items (bill_id, description, amount) VALUES (?, ?, ?)",
                   (bill_id, f"Consultation - {session['full_name']}",
                    doctor["consultation_fee"]))
        for med, _, _, _, _, qty in items:
            db.execute("INSERT INTO bill_items (bill_id, description, amount) VALUES (?, ?, ?)",
                       (bill_id, f"{med['name']} x{qty}",
                        round(med["unit_price"] * qty, 2)))

        # ---- notify patient ----
        patient = db.execute("SELECT user_id FROM patients WHERE id = ?",
                             (appt["patient_id"],)).fetchone()
        if patient and patient["user_id"]:
            db.execute("INSERT INTO notifications (user_id, message) VALUES (?, ?)",
                       (patient["user_id"],
                        f"Your visit on {date.today():%d %b %Y} is complete. "
                        f"Bill #{bill_id} is ready for payment."))
        db.commit()
        flash("Consultation saved, prescription issued and bill generated.", "success")
        return redirect(url_for("doctor.queue"))

    return render_template("doctor/consult.html", appt=appt, medicines=medicines,
                           history=history, form={})


@bp.route("/patients")
@roles_required("doctor")
def patients():
    db = get_db()
    doctor = current_doctor(db)
    rows = db.execute(
        "SELECT DISTINCT p.* FROM patients p JOIN appointments a ON a.patient_id = p.id"
        " WHERE a.doctor_id = ? ORDER BY p.full_name", (doctor["id"],)
    ).fetchall()
    return render_template("doctor/patients.html", patients=rows)


@bp.route("/patients/<int:patient_id>/history")
@roles_required("doctor", "receptionist", "admin")
def patient_history(patient_id):
    db = get_db()
    patient = db.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if patient is None:
        return render_template("error.html", code=404, message="Patient not found."), 404
    records = db.execute(
        "SELECT r.*, u.full_name AS doctor_name FROM medical_records r"
        " JOIN doctors d ON d.id = r.doctor_id JOIN users u ON u.id = d.user_id"
        " WHERE r.patient_id = ? ORDER BY r.visit_date DESC", (patient_id,)
    ).fetchall()
    details = []
    for r in records:
        pres = db.execute(
            "SELECT pi.*, m.name AS medicine_name FROM prescription_items pi"
            " JOIN prescriptions p ON p.id = pi.prescription_id"
            " JOIN medicines m ON m.id = pi.medicine_id WHERE p.record_id = ?",
            (r["id"],)).fetchall()
        details.append({"record": r, "medicines": pres})
    return render_template("doctor/history.html", patient=patient, details=details)
