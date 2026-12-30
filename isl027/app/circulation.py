from datetime import datetime
from flask import abort, redirect, request, url_for
from . import allow, db, web
from .booking import Reservation, checkout_problem, lock_booking
from .users import Notification


@web.post("/reservations/<int:booking_id>/circulation")
def circulate(booking_id):
    allow("Lab Staff", "Admin")
    item, booking = lock_booking(booking_id)
    now = datetime.now()
    action = request.form.get("action")
    if action == "checkout" and booking.status == "Approved":
        # An earlier loan can still be outstanding after its reserved period ends.
        busy = Reservation.query.filter_by(equipment_id=item.id, status="Out").first() is not None
        problem = checkout_problem(booking, item, now, busy)
        if problem:
            abort(409, description=problem)
        booking.status = "Out"
        booking.checkout_time = now
    elif action == "return" and booking.status == "Out":
        booking.status = "Returned"
        # The return closes the loan and starts its history retention period.
        booking.return_time = booking.completed_at = now
    else:
        abort(409)
    # Confirm checkout or return to the borrower.
    db.session.add(Notification(recipient_id=booking.borrower_id, message=f"{item.name}: {'Checked out' if action == 'checkout' else 'Returned'}."))
    db.session.commit()
    return redirect(url_for("web.home"))
