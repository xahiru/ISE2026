from datetime import datetime
from flask import abort, redirect, request, url_for
from flask_login import current_user
from . import allow, db, web
from .booking import Reservation, check_slot, lock_booking, lock_item
from .users import Notification, notify_managers


@web.post("/equipment/<int:item_id>/reserve")
def reserve(item_id):
    allow("Student", "Teacher", "Lab Staff")
    try:
        start = datetime.strptime(request.form["start"], "%Y-%m-%dT%H:%M")
        end = datetime.strptime(request.form["end"], "%Y-%m-%dT%H:%M")
    except ValueError:
        abort(400, description="Enter a valid start and end time.")
    # Check the interval under the equipment lock so competing requests see each other in order.
    item = lock_item(item_id)
    if not datetime.now() < start < end:
        abort(400, description="Choose a future interval with the end after the start.")
    check_slot(item, start, end)
    booking = Reservation(equipment_id=item.id, borrower_id=current_user.id, start_time=start,
                          end_time=end, staff_request=current_user.role == "Lab Staff")
    db.session.add(booking)
    # Notify reviewers permitted to review this request.
    notify_managers(f"New request for {item.name}.", booking.staff_request, current_user.id)
    db.session.commit()
    return redirect(url_for("web.home"))


@web.post("/reservations/<int:booking_id>/cancel")
def cancel(booking_id):
    allow("Student", "Teacher", "Lab Staff")
    item, booking = lock_booking(booking_id)
    # Only the borrower can cancel, and only while the equipment has yet to be checked out.
    if booking.borrower_id != current_user.id or booking.status not in ("Pending", "Approved"):
        abort(403)
    booking.status = "Cancelled"
    booking.completed_at = datetime.now()
    # Confirm cancellation and notify eligible reviewers.
    message = f"{item.name}: Cancelled."
    db.session.add(Notification(recipient_id=booking.borrower_id, message=message))
    notify_managers(message, booking.staff_request or booking.borrower.role == "Lab Staff", current_user.id)
    db.session.commit()
    return redirect(url_for("web.home"))
