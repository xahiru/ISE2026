"""Login, logout and the role-aware dashboard."""
from datetime import date

from flask import (Blueprint, abort, current_app, flash, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash

from .db import get_db
from .utils import login_required

bp = Blueprint("auth", __name__)

# One-click demo accounts. Only active when DEMO_MODE is on (the prototype ships on).
DEMO_ACCOUNTS = {
    "admin": "admin",
    "receptionist": "reception1",
    "doctor": "dr.ali",
    "patient": "patient1",
}


@bp.route("/login", methods=("GET", "POST"))
def login():
    if session.get("user_id"):
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        row = get_db().execute(
            "SELECT * FROM users WHERE lower(username) = lower(?)", (username,)
        ).fetchone()

        if row is None or not check_password_hash(row["password_hash"], password):
            flash("Wrong username or password. Please try again.", "danger")
        elif not row["is_active"]:
            flash("This account has been deactivated. Contact the administrator.", "danger")
        else:
            session.clear()
            session["user_id"] = row["id"]
            session["role"] = row["role"]
            session["full_name"] = row["full_name"]
            session.permanent = True
            flash(f"Welcome back, {row['full_name']}.", "success")
            nxt = request.args.get("next")
            if nxt and nxt.startswith("/"):
                return redirect(nxt)
            return redirect(url_for("auth.dashboard"))

    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/demo/<role>")
def demo_login(role):
    """Demo shortcut: sign in as the default account of a role.

    Disabled automatically when DEMO_MODE is false, which is what a real
    deployment would do (see README, section 'Security notes').
    """
    if not current_app.config.get("DEMO_MODE", True):
        abort(404)
    username = DEMO_ACCOUNTS.get(role)
    row = None
    if username:
        row = get_db().execute("SELECT * FROM users WHERE username = ?",
                               (username,)).fetchone()
    if row is None:
        abort(404)
    session.clear()
    session["user_id"] = row["id"]
    session["role"] = row["role"]
    session["full_name"] = row["full_name"]
    session.permanent = True
    nxt = request.args.get("next")
    if nxt and nxt.startswith("/"):
        return redirect(nxt)
    return redirect(url_for("auth.dashboard"))


@bp.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    role = session["role"]
    today = date.today().isoformat()
    context = {"today": today}

    if role == "admin":
        one = lambda sql, args=(): db.execute(sql, args).fetchone()[0]
        context["stats"] = {
            "patients": one("SELECT COUNT(*) FROM patients"),
            "doctors": one("SELECT COUNT(*) FROM doctors"),
            "today_appointments": one(
                "SELECT COUNT(*) FROM appointments WHERE appointment_date = ?"
                " AND status != 'Cancelled'", (today,)),
            "unpaid": one("SELECT COUNT(*) FROM bills WHERE status = 'Unpaid'"),
            "unpaid_amount": one(
                "SELECT COALESCE(SUM(total_amount), 0) FROM bills WHERE status = 'Unpaid'"),
            "revenue": one(
                "SELECT COALESCE(SUM(total_amount), 0) FROM bills WHERE status = 'Paid'"),
        }
        context["recent"] = db.execute(
            "SELECT a.*, p.full_name AS patient_name, u.full_name AS doctor_name"
            " FROM appointments a JOIN patients p ON p.id = a.patient_id"
            " JOIN doctors d ON d.id = a.doctor_id JOIN users u ON u.id = d.user_id"
            " ORDER BY a.appointment_date DESC, a.time_slot DESC LIMIT 8"
        ).fetchall()
        context["per_doctor"] = db.execute(
            "SELECT u.full_name AS doctor_name, COUNT(a.id) AS total"
            " FROM doctors d JOIN users u ON u.id = d.user_id"
            " LEFT JOIN appointments a ON a.doctor_id = d.id AND a.status != 'Cancelled'"
            " GROUP BY d.id ORDER BY total DESC"
        ).fetchall()

    elif role == "receptionist":
        context["today_list"] = db.execute(
            "SELECT a.*, p.full_name AS patient_name, p.patient_code, u.full_name AS doctor_name"
            " FROM appointments a JOIN patients p ON p.id = a.patient_id"
            " JOIN doctors d ON d.id = a.doctor_id JOIN users u ON u.id = d.user_id"
            " WHERE a.appointment_date = ? AND a.status != 'Cancelled'"
            " ORDER BY a.time_slot", (today,)
        ).fetchall()
        context["unpaid"] = db.execute(
            "SELECT b.*, p.full_name AS patient_name, p.patient_code FROM bills b"
            " JOIN patients p ON p.id = b.patient_id WHERE b.status = 'Unpaid'"
            " ORDER BY b.issued_at DESC LIMIT 8"
        ).fetchall()

    elif role == "doctor":
        doctor = db.execute(
            "SELECT d.* FROM doctors d WHERE d.user_id = ?", (session["user_id"],)
        ).fetchone()
        context["doctor"] = doctor
        if doctor:
            context["queue"] = db.execute(
                "SELECT a.*, p.full_name AS patient_name, p.patient_code, p.gender,"
                " p.date_of_birth FROM appointments a"
                " JOIN patients p ON p.id = a.patient_id"
                " WHERE a.doctor_id = ? AND a.appointment_date = ?"
                " AND a.status IN ('Booked', 'Checked-In') ORDER BY a.time_slot",
                (doctor["id"], today),
            ).fetchall()
            context["upcoming"] = db.execute(
                "SELECT a.*, p.full_name AS patient_name FROM appointments a"
                " JOIN patients p ON p.id = a.patient_id"
                " WHERE a.doctor_id = ? AND a.appointment_date > ? AND a.status != 'Cancelled'"
                " ORDER BY a.appointment_date, a.time_slot LIMIT 8",
                (doctor["id"], today),
            ).fetchall()
            context["seen_today"] = db.execute(
                "SELECT COUNT(*) FROM medical_records WHERE doctor_id = ? AND visit_date = ?",
                (doctor["id"], today),
            ).fetchone()[0]

    elif role == "patient":
        patient = db.execute(
            "SELECT * FROM patients WHERE user_id = ?", (session["user_id"],)
        ).fetchone()
        context["patient"] = patient
        if patient:
            context["next_appointment"] = db.execute(
                "SELECT a.*, u.full_name AS doctor_name, dep.name AS department"
                " FROM appointments a JOIN doctors d ON d.id = a.doctor_id"
                " JOIN users u ON u.id = d.user_id"
                " JOIN departments dep ON dep.id = d.department_id"
                " WHERE a.patient_id = ? AND a.appointment_date >= ?"
                " AND a.status IN ('Booked', 'Checked-In')"
                " ORDER BY a.appointment_date, a.time_slot LIMIT 1",
                (patient["id"], today),
            ).fetchone()
            context["bills"] = db.execute(
                "SELECT * FROM bills WHERE patient_id = ? ORDER BY issued_at DESC LIMIT 5",
                (patient["id"],),
            ).fetchall()
            context["records"] = db.execute(
                "SELECT r.*, u.full_name AS doctor_name FROM medical_records r"
                " JOIN doctors d ON d.id = r.doctor_id JOIN users u ON u.id = d.user_id"
                " WHERE r.patient_id = ? ORDER BY r.visit_date DESC LIMIT 5",
                (patient["id"],),
            ).fetchall()

    return render_template("dashboard.html", **context)
