"""Pages: /, /register, /login, /logout."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app.services.auth_service import register_user, authenticate

bp = Blueprint("auth", __name__)

# Which home page each role sees (FR-02)
ROLE_HOME = {
    "PASSENGER": "passenger.home",
    "DRIVER": "driver.home",
    "ADMIN": "admin.home",
}


@bp.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for(ROLE_HOME[session["role"]]))
    return redirect(url_for("auth.login"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        form = {
            "role": request.form.get("role", ""),
            "name": request.form.get("name", "").strip(),
            "phone": request.form.get("phone", "").strip(),
            "plate": request.form.get("plate", "").strip(),
            "model": request.form.get("model", "").strip(),
        }
        password = request.form.get("password", "")   # never strip or store this

        user_id, errors = register_user(form["role"], form["name"], form["phone"],
                                        password, form["plate"], form["model"])
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("register.html", form=form)

        if form["role"] == "DRIVER":
            flash("Account created. An administrator must approve you before you can go online.",
                  "success")
        else:
            flash("Account created. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form={})


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        user, error = authenticate(phone, password)
        if error:
            flash(error, "error")
            return render_template("login.html", phone=phone)

        session.clear()                  # start from a clean session
        session.permanent = True         # uses the 30-minute lifetime (NFR-06)
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["name"] = user["name"]
        return redirect(url_for(ROLE_HOME[user["role"]]))

    return render_template("login.html", phone="")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
