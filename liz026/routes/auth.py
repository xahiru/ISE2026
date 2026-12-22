
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user

from models import User, MedicalRecord

auth = Blueprint("auth", __name__)


# Admin and staff login
@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password) and user.is_active:

            login_user(user)

            flash("Login successful!", "success")

            return redirect(url_for("auth.dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


# Dashboard
@auth.route("/dashboard")
@login_required
def dashboard():

    medical_record_count = MedicalRecord.query.count()

    return render_template(
        "dashboard.html",
        user=current_user,
        medical_record_count=medical_record_count
    )


# Logout
@auth.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "info")

    return redirect(url_for("auth.login"))
