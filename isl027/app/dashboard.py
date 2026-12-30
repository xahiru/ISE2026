from datetime import datetime, timedelta
from flask import redirect, render_template, request, url_for
from flask_login import current_user, login_required, logout_user
from . import db, web
from sqlalchemy.exc import SQLAlchemyError
from .booking import Reservation, checkout_problem
from .inventory import Equipment, Maintenance
from .users import Notification, User

def database_error(error):  # Roll back failed database operations.
    db.session.rollback()
    return render_template("error.html", message="Database operation failed. Check for duplicate details or retry."), 503

@web.app_context_processor
def notification_count():  # Display unread count in the sidebar.
    try:
        count = Notification.query.filter_by(recipient_id=current_user.id, is_read=False).count() if current_user.is_authenticated else 0
    except SQLAlchemyError:
        db.session.rollback()
        # A failed badge query should still allow the shared layout to render.
        count = 0
    return {"unread_count": count}

@web.get("/")
@login_required
def home():
    role, uid = current_user.role, current_user.id
    view = request.args.get("view", "dashboard")
    view = view if view in ("dashboard", "history", "notifications") else "dashboard"
    finished = ("Returned", "Rejected", "Cancelled")
    # Apply role-based visibility before loading reservations.
    bookings = Reservation.query.order_by(Reservation.start_time.desc())
    if role == "Lab Staff":
        restricted = Reservation.staff_request | Reservation.borrower.has(User.role == "Lab Staff")
        bookings = bookings.filter((Reservation.borrower_id == uid) | ~restricted |
                                   ~Reservation.status.in_(("Pending", *finished)))
    elif role != "Admin":
        bookings = bookings.filter_by(borrower_id=uid)
    rows = bookings.all()
    active = [b for b in rows if b.status in ("Pending", "Approved", "Out")]
    # Preview checkout eligibility; the POST route still validates under lock.
    now = datetime.now()
    checkout_issues = {}
    if view == "dashboard":
        busy = {r[0] for r in db.session.query(Reservation.equipment_id).filter_by(status="Out").all()}
        checkout_issues = {b.id: checkout_problem(b, b.item, now, b.equipment_id in busy)
                           for b in active if b.status == "Approved"}
    # Keep completed records for 30 days; retain legacy records without dates.
    cutoff = now - timedelta(days=30)
    history = [b for b in rows if b.status in finished and (b.completed_at or b.return_time or datetime.max) >= cutoff]
    history.sort(key=lambda b: b.completed_at or b.return_time or b.created_at or datetime.min, reverse=True)
    # Build the statistics for the current actor only.
    counts = [b.status for b in active]
    if role == "Admin":
        stats = {"Users": User.query.count(), "Inactive accounts": User.query.filter_by(is_active=False).count(),
                 "Equipment": Equipment.query.count(), "Active reservations": len(active)}
    elif role == "Lab Staff":
        stats = {"Pending": counts.count("Pending"), "Checked out": counts.count("Out"),
                 "Open maintenance": Maintenance.query.filter_by(status="Open").count(), "My active requests": sum(b.borrower_id == uid for b in active)}
    else:
        stats = {"Pending": counts.count("Pending"), "Approved": counts.count("Approved"),
                 "Checked out": counts.count("Out"), "Returned (history)": sum(b.status == "Returned" for b in history)}
    # Load only the signed-in user's notifications.
    notes = Notification.query.filter_by(recipient_id=uid).order_by(Notification.id.desc()).all()
    return render_template("home.html", bookings=history if view == "history" else active, notes=notes, view=view, stats=stats, checkout_issues=checkout_issues)

@web.post("/messages/<int:note_id>/read")
@login_required
def read(note_id):  # Mark only the current user's notification as read.
    note = Notification.query.filter_by(id=note_id, recipient_id=current_user.id).first_or_404()
    note.is_read = True
    db.session.commit()
    return redirect(url_for("web.home", view="notifications"))

# Mark all notifications belonging to the current user as read.
@web.post("/messages/read-all")
@login_required
def read_all():
    Notification.query.filter_by(recipient_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return redirect(url_for("web.home", view="notifications"))


@web.post("/logout")
@login_required
def signout():  # End the current login session.
    logout_user()
    return redirect(url_for("web.signin"))
