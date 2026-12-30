"""Driver pages: go online/offline, answer offers, run trips, see earnings."""
from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from app.config import Config
from app.security import login_required
from app.db import fetch_all
from app.services.driver_service import get_driver, go_online, go_offline, get_earnings, DriverError
from app.services.matching import expire_offers, get_pending_offer, accept_offer, reject_offer, OfferError
from app.services.ride_service import get_driver_active_ride, start_trip, complete_trip, RideError

bp = Blueprint("driver", __name__, url_prefix="/driver")


@bp.route("/")
@login_required("DRIVER")
def home():
    expire_offers()
    uid = session["user_id"]
    driver = get_driver(uid)
    offer = get_pending_offer(uid) if driver["driver_status"] == "ONLINE_AVAILABLE" else None
    active = get_driver_active_ride(uid)
    live = driver["driver_status"] in ("ONLINE_AVAILABLE", "ON_TRIP")
    return render_template("driver_home.html", driver=driver, offer=offer, active=active,
                           places=fetch_all("SELECT id, name FROM places ORDER BY name"),
                           refresh=Config.PAGE_REFRESH_SECONDS if live else None)


@bp.route("/online", methods=["POST"])
@login_required("DRIVER")
def online():
    try:
        go_online(session["user_id"], request.form.get("place_id", ""))
        flash("You are online.", "success")
    except DriverError as e:
        flash(str(e), "error")
    return redirect(url_for("driver.home"))


@bp.route("/offline", methods=["POST"])
@login_required("DRIVER")
def offline():
    try:
        go_offline(session["user_id"])
        flash("You are offline.", "success")
    except DriverError as e:
        flash(str(e), "error")
    return redirect(url_for("driver.home"))


@bp.route("/offer/<int:ride_id>/<action>", methods=["POST"])
@login_required("DRIVER")
def answer_offer(ride_id, action):
    try:
        if action == "accept":
            accept_offer(session["user_id"], ride_id)
            flash("Ride accepted. Drive to the pickup point.", "success")
        elif action == "reject":
            reject_offer(session["user_id"], ride_id)
            flash("Request rejected.", "success")
    except OfferError as e:
        flash(str(e), "error")
    return redirect(url_for("driver.home"))


@bp.route("/ride/<int:ride_id>/start", methods=["POST"])
@login_required("DRIVER")
def start(ride_id):
    try:
        start_trip(ride_id, session["user_id"])
        flash("Trip started.", "success")
    except RideError as e:
        flash(str(e), "error")
    return redirect(url_for("driver.home"))


@bp.route("/ride/<int:ride_id>/complete", methods=["POST"])
@login_required("DRIVER")
def complete(ride_id):
    try:
        out = complete_trip(ride_id, session["user_id"])
        flash(f"Trip completed. Fare ¥{out['fare']}, your earning ¥{out['earning']}.", "success")
    except RideError as e:
        flash(str(e), "error")
    except Exception:
        flash("Error, try again.", "error")        # SD-02 [save fails]: ride stays IN_PROGRESS
    return redirect(url_for("driver.home"))


@bp.route("/earnings")
@login_required("DRIVER")
def earnings():
    totals, recent = get_earnings(session["user_id"])
    return render_template("driver_earnings.html", totals=totals, recent=recent)
