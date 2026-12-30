"""Administrator area: staff accounts, departments, medicine stock and reports."""
from flask import (Blueprint, flash, redirect, render_template, request, session,
                   url_for)
from werkzeug.security import generate_password_hash

from .db import get_db
from .utils import roles_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/users")
@roles_required("admin")
def users():
    db = get_db()
    role = request.args.get("role") or "all"
    sql = ("SELECT u.*, d.specialization, dep.name AS department FROM users u"
           " LEFT JOIN doctors d ON d.user_id = u.id"
           " LEFT JOIN departments dep ON dep.id = d.department_id")
    args = []
    if role != "all":
        sql += " WHERE u.role = ?"
        args.append(role)
    sql += " ORDER BY u.role, u.full_name"
    rows = db.execute(sql, args).fetchall()
    return render_template("admin/users.html", users=rows, role=role)


@bp.route("/users/new", methods=("GET", "POST"))
@roles_required("admin")
def user_new():
    db = get_db()
    departments = db.execute("SELECT * FROM departments ORDER BY name").fetchall()
    if request.method == "POST":
        form = request.form
        username = (form.get("username") or "").strip()
        password = form.get("password") or ""
        full_name = (form.get("full_name") or "").strip()
        role = form.get("role")
        errors = []
        if not username:
            errors.append("Username is required.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if not full_name:
            errors.append("Full name is required.")
        if role not in ("admin", "doctor", "receptionist"):
            errors.append("Choose a valid staff role.")
        if db.execute("SELECT 1 FROM users WHERE lower(username) = lower(?)",
                      (username,)).fetchone():
            errors.append("That username already exists.")
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("admin/user_form.html", departments=departments, form=form)

        cur = db.execute(
            "INSERT INTO users (username, password_hash, role, full_name, email, phone)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (username, generate_password_hash(password), role, full_name,
             form.get("email"), form.get("phone")))
        if role == "doctor":
            db.execute(
                "INSERT INTO doctors (user_id, department_id, specialization,"
                " consultation_fee, room) VALUES (?, ?, ?, ?, ?)",
                (cur.lastrowid, form.get("department_id"), form.get("specialization"),
                 float(form.get("consultation_fee") or 50), form.get("room")))
        db.commit()
        flash(f"{role.title()} account '{username}' created.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", departments=departments, form={})


@bp.route("/users/<int:user_id>/toggle", methods=("POST",))
@roles_required("admin")
def user_toggle(user_id):
    db = get_db()
    if user_id == session["user_id"]:
        flash("You cannot deactivate your own account.", "warning")
    else:
        db.execute("UPDATE users SET is_active = 1 - is_active WHERE id = ?", (user_id,))
        db.commit()
        flash("Account status updated.", "success")
    return redirect(request.referrer or url_for("admin.users"))


@bp.route("/departments", methods=("GET", "POST"))
@roles_required("admin")
def departments():
    db = get_db()
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        if not name:
            flash("Department name is required.", "danger")
        else:
            try:
                db.execute("INSERT INTO departments (name, description) VALUES (?, ?)",
                           (name, request.form.get("description")))
                db.commit()
                flash(f"Department '{name}' added.", "success")
            except Exception:
                db.rollback()
                flash("That department already exists.", "warning")
        return redirect(url_for("admin.departments"))
    rows = db.execute(
        "SELECT dep.*, COUNT(d.id) AS doctor_count FROM departments dep"
        " LEFT JOIN doctors d ON d.department_id = dep.id GROUP BY dep.id ORDER BY dep.name"
    ).fetchall()
    return render_template("admin/departments.html", departments=rows)


@bp.route("/medicines", methods=("GET", "POST"))
@roles_required("admin")
def medicines():
    db = get_db()
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        try:
            price = float(request.form.get("unit_price") or 0)
            stock = int(request.form.get("stock") or 0)
        except ValueError:
            price, stock = -1, -1
        if not name or price < 0 or stock < 0:
            flash("Enter a medicine name and non-negative price and stock.", "danger")
        else:
            try:
                db.execute("INSERT INTO medicines (name, unit, unit_price, stock)"
                           " VALUES (?, ?, ?, ?)",
                           (name, request.form.get("unit") or "tablet", price, stock))
                db.commit()
                flash(f"Medicine '{name}' added.", "success")
            except Exception:
                db.rollback()
                flash("That medicine already exists.", "warning")
        return redirect(url_for("admin.medicines"))
    rows = db.execute("SELECT * FROM medicines ORDER BY name").fetchall()
    return render_template("admin/medicines.html", medicines=rows)


@bp.route("/medicines/<int:medicine_id>/stock", methods=("POST",))
@roles_required("admin")
def medicine_stock(medicine_id):
    db = get_db()
    try:
        amount = int(request.form.get("amount") or 0)
    except ValueError:
        amount = 0
    db.execute("UPDATE medicines SET stock = MAX(stock + ?, 0) WHERE id = ?",
               (amount, medicine_id))
    db.commit()
    flash("Stock updated.", "success")
    return redirect(url_for("admin.medicines"))


@bp.route("/reports")
@roles_required("admin", "receptionist")
def reports():
    db = get_db()
    by_department = db.execute(
        "SELECT dep.name, COUNT(a.id) AS visits,"
        " COALESCE(SUM(b.total_amount), 0) AS revenue"
        " FROM departments dep LEFT JOIN doctors d ON d.department_id = dep.id"
        " LEFT JOIN appointments a ON a.doctor_id = d.id AND a.status = 'Completed'"
        " LEFT JOIN bills b ON b.appointment_id = a.id"
        " GROUP BY dep.id ORDER BY revenue DESC").fetchall()
    status_counts = db.execute(
        "SELECT status, COUNT(*) AS total FROM appointments GROUP BY status").fetchall()
    unpaid = db.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(total_amount), 0) AS amount"
        " FROM bills WHERE status = 'Unpaid'").fetchone()
    low_stock = db.execute(
        "SELECT * FROM medicines WHERE stock < 100 ORDER BY stock").fetchall()
    top_doctors = db.execute(
        "SELECT u.full_name, COUNT(a.id) AS visits FROM doctors d"
        " JOIN users u ON u.id = d.user_id"
        " LEFT JOIN appointments a ON a.doctor_id = d.id AND a.status = 'Completed'"
        " GROUP BY d.id ORDER BY visits DESC LIMIT 5").fetchall()
    return render_template("admin/reports.html", by_department=by_department,
                           status_counts=status_counts, unpaid=unpaid,
                           low_stock=low_stock, top_doctors=top_doctors)
