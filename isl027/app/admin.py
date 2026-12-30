from flask import abort, redirect, render_template, request, url_for
from flask_login import current_user
from . import allow, db, web
from .auth import password_input
from .users import ROLES, User


@web.get("/users")
def accounts():
    allow("Admin")
    return render_template("users.html", users=User.query.order_by(User.name).all(), roles=ROLES)


@web.post("/users/<int:user_id>")
def manage_user(user_id):
    allow("Admin")
    # Serialize administrator changes and recheck the acting admin under lock.
    actor_id = current_user.id
    active_admins = User.query.filter_by(role="Admin", is_active=True).order_by(User.id).with_for_update().all()
    if actor_id not in {admin.id for admin in active_admins}:
        abort(403, description="Administrator access is no longer active.")
    # Reload the target under lock so access changes use its current role and activation state.
    user = User.query.filter_by(id=user_id).populate_existing().with_for_update().first_or_404()
    action = request.form.get("action")
    if action == "password":
        user.set_password(password_input())
    elif action == "access":
        # Keeping the acting admin active prevents removal of the last admin.
        if user.id == actor_id:
            abort(403, description="You cannot change your own administrator access.")
        role = request.form.get("role")
        if role not in ROLES:
            abort(400)
        if role == "Admin" and user.role != "Admin" and "active" not in request.form:
            abort(400, description="An administrator must have an active account.")
        user.role = role
        user.is_active = "active" in request.form
    else:
        abort(403)
    db.session.commit()
    return redirect(url_for("web.accounts"))
