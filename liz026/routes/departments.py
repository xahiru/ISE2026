
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import login_required

from extensions import db
from models import Department


departments = Blueprint("departments", __name__)


# ==========================================
# DEPARTMENT LIST
# ==========================================

@departments.route("/departments")
@login_required
def department_list():

    all_departments = Department.query.order_by(
        Department.department_name
    ).all()

    return render_template(
        "departments.html",
        departments=all_departments
    )


# ==========================================
# ADD NEW DEPARTMENT
# ==========================================

@departments.route("/departments/add", methods=["GET", "POST"])
@login_required
def add_department():

    if request.method == "POST":

        department_name = request.form.get(
            "department_name", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        if not department_name:
            flash("Department name is required.", "danger")
            return redirect(url_for("departments.add_department"))

        existing_department = Department.query.filter_by(
            department_name=department_name
        ).first()

        if existing_department:
            flash("Department already exists.", "danger")
            return redirect(url_for("departments.add_department"))

        new_department = Department(
            department_name=department_name,
            description=description
        )

        db.session.add(new_department)
        db.session.commit()

        flash("Department added successfully!", "success")

        return redirect(url_for("departments.department_list"))

    return render_template("add_department.html")
