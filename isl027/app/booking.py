from flask import abort
from . import db
from .inventory import Equipment


class Reservation(db.Model):
    __tablename__ = "reservations"
    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.ForeignKey("equipment.id"), nullable=False)
    borrower_id = db.Column(db.ForeignKey("users.id"), nullable=False)
    reviewer_id = db.Column(db.ForeignKey("users.id"))
    # Keep the role at request time so a later role change cannot bypass staff review rules.
    staff_request = db.Column(db.Boolean, nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    checkout_time = db.Column(db.DateTime)
    return_time = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default="Pending")
    item = db.relationship(Equipment)
    # Both relationships point to users, so each must specify which foreign key to follow.
    borrower = db.relationship("User", foreign_keys=[borrower_id])
    # Resolve the reviewer name using the existing foreign key.
    reviewer = db.relationship("User", foreign_keys=[reviewer_id])


def lock_item(item_id):
    # All booking and maintenance changes take this lock first.
    return Equipment.query.filter_by(id=item_id).with_for_update().first_or_404()


def lock_booking(booking_id):
    item_id = db.session.query(Reservation.equipment_id).filter_by(id=booking_id).first_or_404()[0]
    item = lock_item(item_id)
    booking = Reservation.query.filter_by(id=booking_id).with_for_update().first_or_404()
    return item, booking


def check_slot(item, start, end, exclude=0):
    bookings = Reservation.query.filter_by(equipment_id=item.id)
    # Strict inequalities allow one reservation to start exactly when another ends.
    busy = bookings.filter(Reservation.id != exclude, Reservation.status.in_(("Pending", "Approved", "Out")),
                           Reservation.start_time < end, Reservation.end_time > start).first()
    if item.status == "Maintenance" or busy:
        abort(409, description="Equipment is under maintenance or the requested times overlap.")


def checkout_problem(booking, item, now, busy):
    # Explain why an approved reservation cannot be checked out yet.
    if now < booking.start_time:
        return "Reservation period has not started."
    if now >= booking.end_time:
        return "Reservation period has expired."
    if item.status == "Maintenance":
        return "Equipment is under maintenance."
    if busy:
        return "The previous borrower must return this item first."
    return None
