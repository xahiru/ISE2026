"""Passenger pages: book, track, cancel, pay, rate, history."""
import time
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, abort
from app.config import Config
from app.security import login_required
from app.db import fetch_all, fetch_one
from app.services.fare import estimate_fare
from app.services.map_service import MapServiceError
from app.services.matching import expire_offers
from app.services.payment_service import pay_ride, get_payments
from app.services.ride_service import (RideError, create_ride, get_active_ride, get_ride_for_passenger,
                                       get_unpaid_rides, get_history, cancel_ride, rate_driver)
from app.services.tracking import driver_position

bp = Blueprint("passenger", __name__, url_prefix="/passenger")


@bp.route("/")
@login_required("PASSENGER")
def home():
    expire_offers()
    return render_template("passenger_home.html",
                           active=get_active_ride(session["user_id"]),
                           unpaid=get_unpaid_rides(session["user_id"]))


@bp.route("/estimate", methods=["GET", "POST"])
@login_required("PASSENGER")
def estimate():
    """Fare estimate before booking (UC-01 steps 1-3, FR-04, FR-05)."""
    places = fetch_all("SELECT id, name FROM places ORDER BY name")
    result = None
    pickup_id = dest_id = ""

    if request.method == "POST":
        pickup_id = request.form.get("pickup_id", "")
        dest_id = request.form.get("dest_id", "")

        if pickup_id == dest_id:                               # alternative flow A1
            flash("Choose different places for pickup and destination.", "error")
        else:
            pickup = fetch_one("SELECT name, lat, lng FROM places WHERE id = %s", (pickup_id,))
            dest = fetch_one("SELECT name, lat, lng FROM places WHERE id = %s", (dest_id,))
            if pickup is None or dest is None:
                flash("Please choose both places from the list.", "error")
            else:
                started = time.perf_counter()
                try:
                    result = estimate_fare(pickup, dest)
                except MapServiceError:                        # exception flow E1
                    flash("Distance unavailable, try again.", "error")
                else:
                    result["pickup_name"] = pickup["name"]
                    result["dest_name"] = dest["name"]
                    # Shown on the page as evidence for NFR-01 (estimate within 2 s)
                    result["elapsed_ms"] = round((time.perf_counter() - started) * 1000)

    return render_template("estimate.html", places=places, result=result,
                           pickup_id=pickup_id, dest_id=dest_id)


@bp.route("/ride/request", methods=["POST"])
@login_required("PASSENGER")
def request_ride():
    """Confirm ride (UC-01 steps 4-6)."""
    try:
        ride_id = create_ride(session["user_id"], request.form.get("pickup_id", ""),
                              request.form.get("dest_id", ""))
    except RideError as e:
        flash(str(e), "error")
        return redirect(url_for("passenger.estimate"))
    return redirect(url_for("passenger.ride", ride_id=ride_id))


@bp.route("/ride/<int:ride_id>")
@login_required("PASSENGER")
def ride(ride_id):
    """Live ride page. Reloads every 3 seconds while the ride is active (FR-08)."""
    expire_offers()                                            # applies the 20 s timeout
    r = get_ride_for_passenger(ride_id, session["user_id"])
    if r is None:
        abort(404)

    tracking = None
    if r["status"] in ("MATCHED", "DRIVER_ARRIVING") and r["driver_lat"] is not None:
        tracking = driver_position(r["driver_lat"], r["driver_lng"], r["pickup_lat"],
                                   r["pickup_lng"], r["seconds_since_matched"])
    live = r["status"] in ("REQUESTED", "MATCHED", "DRIVER_ARRIVING", "IN_PROGRESS")
    return render_template("ride.html", r=r, tracking=tracking,
                           payments=get_payments(ride_id),
                           refresh=Config.PAGE_REFRESH_SECONDS if live else None,
                           max_attempts=Config.MAX_PAYMENT_ATTEMPTS,
                           fee=Config.CANCELLATION_FEE, free_minutes=Config.FREE_CANCEL_MINUTES)


@bp.route("/ride/<int:ride_id>/cancel", methods=["POST"])
@login_required("PASSENGER")
def cancel(ride_id):
    """UC-03. If a fee applies the passenger must confirm it first."""
    try:
        out = cancel_ride(ride_id, session["user_id"], request.form.get("accept_fee") == "1")
    except RideError as e:
        flash(str(e), "error")
        return redirect(url_for("passenger.ride", ride_id=ride_id))
    if out["result"] == "FEE_REQUIRED":
        return render_template("cancel_confirm.html", ride_id=ride_id, fee=out["fee"])
    if out["fee"] > 0:
        flash(f"Ride cancelled. A cancellation fee of ¥{out['fee']} was recorded.", "success")
    else:
        flash("Ride cancelled. No fee.", "success")
    return redirect(url_for("passenger.ride", ride_id=ride_id))


@bp.route("/ride/<int:ride_id>/pay", methods=["POST"])
@login_required("PASSENGER")
def pay(ride_id):
    """UC-04. The 'simulate decline' box is a demo switch for the simulated Payment Service."""
    try:
        result = pay_ride(ride_id, session["user_id"],
                          force_decline=request.form.get("simulate") == "decline")
    except RideError as e:
        flash(str(e), "error")
        return redirect(url_for("passenger.ride", ride_id=ride_id))
    messages = {
        "SUCCESS": ("Payment successful. Thank you!", "success"),
        "ALREADY_PAID": ("This ride is already paid. You were not charged again.", "success"),
        "FAILED": ("Payment failed. You can try again.", "error"),
        "BLOCKED": ("Payment failed 3 times. New rides are blocked until support settles it.", "error"),
    }
    flash(*messages[result])
    return redirect(url_for("passenger.ride", ride_id=ride_id))


@bp.route("/ride/<int:ride_id>/rate", methods=["POST"])
@login_required("PASSENGER")
def rate(ride_id):
    try:
        rate_driver(ride_id, session["user_id"], request.form.get("stars", ""))
        flash("Thank you for rating your driver.", "success")
    except RideError as e:
        flash(str(e), "error")
    return redirect(url_for("passenger.ride", ride_id=ride_id))


@bp.route("/history")
@login_required("PASSENGER")
def history():
    return render_template("history.html", rides=get_history(session["user_id"]))
