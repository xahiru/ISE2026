"""Administrator pages."""
from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from app.security import login_required
from app.db import fetch_one
from app.services import admin_service as svc

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@login_required("ADMIN")
def home():
    return render_template("admin_home.html", n=svc.dashboard_numbers())


@bp.route("/users")
@login_required("ADMIN")
def users():
    q, role = request.args.get("q", "").strip(), request.args.get("role", "")
    return render_template("admin_users.html", users=svc.list_users(q, role), q=q, role=role)


@bp.route("/users/<int:user_id>/status", methods=["POST"])
@login_required("ADMIN")
def user_status(user_id):
    try:
        svc.set_account_status(session["user_id"], user_id, request.form.get("status", ""))
        flash("Account updated.", "success")
    except svc.AdminError as e:
        flash(str(e), "error")
    return redirect(request.referrer or url_for("admin.users"))


@bp.route("/drivers")
@login_required("ADMIN")
def drivers():
    return render_template("admin_drivers.html", drivers=svc.list_drivers())


@bp.route("/drivers/<int:user_id>/approval", methods=["POST"])
@login_required("ADMIN")
def approval(user_id):
    try:
        svc.set_approval(user_id, request.form.get("decision", ""))
        flash("Driver updated.", "success")
    except svc.AdminError as e:
        flash(str(e), "error")
    return redirect(url_for("admin.drivers"))


@bp.route("/trips")
@login_required("ADMIN")
def trips():
    status = request.args.get("status", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    return render_template("admin_trips.html", trips=svc.list_trips(status, date_from, date_to),
                           status=status, date_from=date_from, date_to=date_to)


@bp.route("/rides/<int:ride_id>/settle", methods=["POST"])
@login_required("ADMIN")
def settle(ride_id):
    try:
        svc.settle_payment(ride_id)
        flash("Payment marked as settled.", "success")
    except svc.AdminError as e:
        flash(str(e), "error")
    return redirect(url_for("admin.trips"))


@bp.route("/fares", methods=["GET", "POST"])
@login_required("ADMIN")
def fares():
    if request.method == "POST":
        try:
            svc.update_fares(session["user_id"], request.form.get("base_fee", ""),
                             request.form.get("rate_per_km", ""))
            flash("New fare settings saved. They apply to rides requested from now on.", "success")
        except svc.AdminError as e:
            flash(str(e), "error")
        return redirect(url_for("admin.fares"))
    return render_template("admin_fares.html", history=svc.get_fare_history())
