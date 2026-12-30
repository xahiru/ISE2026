"""Administrator screens: users, doctors, summary report, audit log.

Requirements covered: FR-04, FR-23, FR-24, FR-25, NFR-01, NFR-02.
"""
import re
import sqlite3
from datetime import datetime

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from auth import role_required
from billing import parse_money
from clinical import log_access
from db import get_db

bp = Blueprint("admin", __name__, url_prefix="/admin")

USERNAME = re.compile(r"^[A-Za-z0-9._-]{3,30}$")
STAFF_ROLES = ("admin", "receptionist")      # doctors are added on the Doctors page,
                                             # patients register themselves or at reception


def check_account(username, password):
    errors = []
    if not USERNAME.match(username):
        errors.append("Username must be 3-30 characters: letters, digits, dot, dash or underscore.")
    if len(password) < 8:
        errors.append("Password must be at least 8 characters.")
    return errors


def get_user(db, user_id):
    user = db.execute(
        "SELECT u.*, COALESCE(d.full_name, p.full_name) AS full_name FROM users u "
        "LEFT JOIN doctors d ON d.user_id = u.id LEFT JOIN patients p ON p.user_id = u.id "
        "WHERE u.id = ?", (user_id,)).fetchone()
    if user is None:
        abort(404)
    return user


# ---------- FR-25: summary report ----------
@bp.route("/")
@role_required("admin")
def home():
    db = get_db()
    one = lambda sql: db.execute(sql).fetchone()[0]
    stats = {
        "patients": one("SELECT COUNT(*) FROM patients"),
        "doctors": one("SELECT COUNT(*) FROM doctors"),
        "users": one("SELECT COUNT(*) FROM users WHERE is_active = 1"),
        "appointments": one("SELECT COUNT(*) FROM appointments"),
    }
    by_status = {r["status"]: r["n"] for r in db.execute(
        "SELECT status, COUNT(*) AS n FROM appointments GROUP BY status")}
    money = db.execute(
        "SELECT COUNT(*) AS bills, "
        "COALESCE(SUM(CASE WHEN status = 'paid' THEN amount END), 0) AS paid, "
        "COALESCE(SUM(CASE WHEN status = 'unpaid' THEN amount END), 0) AS unpaid FROM bills").fetchone()
    per_doctor = db.execute(
        "SELECT d.full_name, d.specialty, COUNT(a.id) AS total, "
        "COALESCE(SUM(CASE WHEN a.status = 'completed' THEN 1 ELSE 0 END), 0) AS completed "
        "FROM doctors d LEFT JOIN appointments a ON a.doctor_id = d.id "
        "GROUP BY d.id ORDER BY total DESC, d.full_name").fetchall()
    recent = db.execute(
        "SELECT l.timestamp, l.action, u.username FROM audit_log l LEFT JOIN users u ON u.id = l.user_id "
        "ORDER BY l.id DESC LIMIT 8").fetchall()
    return render_template("admin_home.html", stats=stats, by_status=by_status, money=money,
                           per_doctor=per_doctor, recent=recent)


# ---------- FR-04: user accounts ----------
@bp.route("/users")
@role_required("admin")
def users():
    db = get_db()
    role = request.args.get("role", "")
    sql = ("SELECT u.id, u.username, u.role, u.is_active, u.locked_until, "
           "COALESCE(d.full_name, p.full_name) AS full_name FROM users u "
           "LEFT JOIN doctors d ON d.user_id = u.id LEFT JOIN patients p ON p.user_id = u.id ")
    if role in ("admin", "doctor", "receptionist", "patient"):
        rows = db.execute(sql + "WHERE u.role = ? ORDER BY u.username", (role,)).fetchall()
    else:
        role = ""
        rows = db.execute(sql + "ORDER BY u.role, u.username").fetchall()
    return render_template("admin_users.html", rows=rows, role=role,
                           now=datetime.now().isoformat())


@bp.route("/users/new", methods=("GET", "POST"))
@role_required("admin")
def new_user():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "")
        errors = check_account(username, password)
        if role not in STAFF_ROLES:
            errors.append("Please choose a role.")
        if not errors:
            db = get_db()
            try:
                db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                           (username, generate_password_hash(password), role))
                log_access(db, g.user["id"], f"CREATE_USER {username} ({role})")
                db.commit()
            except sqlite3.IntegrityError:
                db.rollback()
                errors.append("That username is already taken.")
            else:
                flash(f"Account '{username}' created.", "success")
                return redirect(url_for("admin.users"))
        for message in errors:
            flash(message, "error")
    return render_template("admin_user_new.html", form=request.form, roles=STAFF_ROLES)


@bp.route("/users/<int:user_id>")
@role_required("admin")
def user_detail(user_id):
    user = get_user(get_db(), user_id)
    locked = bool(user["locked_until"] and user["locked_until"] > datetime.now().isoformat())
    return render_template("admin_user.html", user=user, locked=locked)


@bp.route("/users/<int:user_id>/active", methods=("POST",))
@role_required("admin")
def set_active(user_id):
    db = get_db()
    user = get_user(db, user_id)
    active = 1 if request.form.get("active") == "1" else 0
    if not active and user_id == g.user["id"]:
        flash("You cannot deactivate your own account.", "error")
    else:
        db.execute("UPDATE users SET is_active = ? WHERE id = ?", (active, user_id))
        log_access(db, g.user["id"], f"{'ACTIVATE' if active else 'DEACTIVATE'}_USER {user['username']}")
        db.commit()
        flash(f"Account '{user['username']}' {'activated' if active else 'deactivated'}.", "success")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@bp.route("/users/<int:user_id>/password", methods=("POST",))
@role_required("admin")
def reset_password(user_id):
    db = get_db()
    user = get_user(db, user_id)
    password = request.form.get("password", "")
    if len(password) < 8:
        flash("Password must be at least 8 characters.", "error")
    else:
        db.execute("UPDATE users SET password_hash = ?, failed_attempts = 0, locked_until = NULL WHERE id = ?",
                   (generate_password_hash(password), user_id))
        log_access(db, g.user["id"], f"RESET_PASSWORD {user['username']}")
        db.commit()
        flash("Password changed.", "success")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@bp.route("/users/<int:user_id>/unlock", methods=("POST",))
@role_required("admin")
def unlock(user_id):
    db = get_db()
    user = get_user(db, user_id)
    db.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?", (user_id,))
    log_access(db, g.user["id"], f"UNLOCK_USER {user['username']}")
    db.commit()
    flash("Account unlocked.", "success")
    return redirect(url_for("admin.user_detail", user_id=user_id))


# ---------- FR-23: doctors ----------
@bp.route("/doctors")
@role_required("admin")
def doctors():
    rows = get_db().execute(
        "SELECT d.id, d.full_name, d.specialty, d.consultation_fee, u.username, "
        "COALESCE(u.is_active, 1) AS active FROM doctors d LEFT JOIN users u ON u.id = d.user_id "
        "ORDER BY d.full_name").fetchall()
    return render_template("admin_doctors.html", rows=rows)


def read_doctor_form(form):
    full_name = form.get("full_name", "").strip()
    specialty = form.get("specialty", "").strip()
    fee = parse_money(form.get("consultation_fee"))
    errors = []
    if not full_name:
        errors.append("Doctor's name is required.")
    if not specialty:
        errors.append("Specialty is required.")
    if fee is None:
        errors.append("Please enter a valid consultation fee (0 or more).")
    return full_name, specialty, fee, errors


@bp.route("/doctors/new", methods=("GET", "POST"))
@role_required("admin")
def new_doctor():
    if request.method == "POST":
        full_name, specialty, fee, errors = read_doctor_form(request.form)
        username = request.form.get("username", "").strip()
        errors += check_account(username, request.form.get("password", ""))
        if not errors:
            db = get_db()
            try:
                uid = db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'doctor')",
                                 (username, generate_password_hash(request.form["password"]))).lastrowid
                db.execute("INSERT INTO doctors (user_id, full_name, specialty, consultation_fee) "
                           "VALUES (?, ?, ?, ?)", (uid, full_name, specialty, fee))
                log_access(db, g.user["id"], f"CREATE_DOCTOR {full_name}")
                db.commit()
            except sqlite3.IntegrityError:
                db.rollback()
                errors.append("That username is already taken.")
            else:
                flash(f"{full_name} added.", "success")
                return redirect(url_for("admin.doctors"))
        for message in errors:
            flash(message, "error")
    return render_template("admin_doctor_form.html", form=request.form, doctor=None)


@bp.route("/doctors/<int:doctor_id>/edit", methods=("GET", "POST"))
@role_required("admin")
def edit_doctor(doctor_id):
    db = get_db()
    doctor = db.execute("SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
    if doctor is None:
        abort(404)
    if request.method == "POST":
        full_name, specialty, fee, errors = read_doctor_form(request.form)
        if not errors:
            db.execute("UPDATE doctors SET full_name = ?, specialty = ?, consultation_fee = ? WHERE id = ?",
                       (full_name, specialty, fee, doctor_id))
            log_access(db, g.user["id"], f"UPDATE_DOCTOR {full_name}")
            db.commit()
            flash("Doctor updated.", "success")
            return redirect(url_for("admin.doctors"))
        for message in errors:
            flash(message, "error")
    return render_template("admin_doctor_form.html", form=request.form, doctor=doctor)


# ---------- FR-24: audit log ----------
@bp.route("/audit")
@role_required("admin")
def audit():
    patient_id = request.args.get("patient_id", type=int)
    sql = ("SELECT l.timestamp, l.action, u.username, l.patient_id, p.full_name AS patient "
           "FROM audit_log l LEFT JOIN users u ON u.id = l.user_id "
           "LEFT JOIN patients p ON p.id = l.patient_id ")
    if patient_id:
        rows = get_db().execute(sql + "WHERE l.patient_id = ? ORDER BY l.id DESC LIMIT 200",
                                (patient_id,)).fetchall()
    else:
        rows = get_db().execute(sql + "ORDER BY l.id DESC LIMIT 200").fetchall()
    return render_template("admin_audit.html", rows=rows, patient_id=patient_id)
