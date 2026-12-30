"""Web layer (routes). Business rules live in services.py, database code in db.py."""
import os, time
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, g, render_template, request, redirect, url_for, session, flash, abort
import config, db, services
from services import ServiceError

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY", "dev-change-me"),
                      DATABASE=os.path.join(os.path.dirname(__file__), "powerbank.db"),
                      PERMANENT_SESSION_LIFETIME=timedelta(minutes=config.SESSION_MINUTES))
    if test_config:
        app.config.update(test_config)
    with db.get_conn(app.config["DATABASE"]) as c:
        db.init_db(c)
    last_check = {"t": 0.0}

    def conn():
        if "db" not in g:
            g.db = db.get_conn(app.config["DATABASE"])
        return g.db

    @app.teardown_appcontext
    def close_db(_):
        c = g.pop("db", None)
        if c is not None:
            c.close()

    @app.before_request
    def load_user():
        g.user = None
        if "user_id" in session:
            g.user = conn().execute("SELECT * FROM users WHERE user_id=? AND is_active=1", (session["user_id"],)).fetchone()
            if g.user is None:
                session.clear()
        if time.time() - last_check["t"] > 30:     # the Timer actor, throttled
            last_check["t"] = time.time()
            services.run_overdue_check(conn())

    @app.template_filter("money")
    def money(v):
        return f"{(v or 0):.2f} CNY"

    @app.template_filter("mins")
    def mins(v):
        v = int(v); return f"{v // 60} h {v % 60} min"

    def login_required(f):
        @wraps(f)
        def wrapper(*a, **k):
            if g.user is None:
                flash("Please log in first.", "error")
                return redirect(url_for("login"))
            return f(*a, **k)
        return wrapper

    def admin_required(f):
        @wraps(f)
        def wrapper(*a, **k):
            if g.user is None:
                return redirect(url_for("login"))
            if g.user["role"] != "admin":
                abort(403)
            return f(*a, **k)
        return wrapper

    def attempt(fn, ok=None):
        """Run a service call and show its error (or success message) as a flash message."""
        try:
            result = fn()
            if ok: flash(ok, "ok")
            return result
        except ServiceError as e:
            flash(str(e), "error")
        except (ValueError, TypeError):
            flash("Invalid input.", "error")
        return None

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("message.html", title="Access denied", text="This page is for administrators only."), 403

    # ---------- accounts ----------
    @app.route("/")
    def index():
        return redirect(url_for("stations" if g.user else "login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            uid = attempt(lambda: services.register_user(conn(), request.form.get("name"), request.form.get("email"),
                                                          request.form.get("phone"), request.form.get("password")),
                          "Account created. You can log in now.")
            if uid: return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            u = attempt(lambda: services.authenticate(conn(), request.form.get("email"), request.form.get("password")))
            if u:
                session.clear(); session["user_id"] = u["user_id"]; session.permanent = True
                return redirect(url_for("admin_dashboard" if u["role"] == "admin" else "stations"))
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear(); flash("You are logged out.", "ok")
        return redirect(url_for("login"))

    # ---------- user pages ----------
    @app.route("/stations")
    @login_required
    def stations():
        q = request.args.get("q", "").strip()
        rows = services.list_stations(conn(), q)
        banks = {s["station_id"]: services.available_banks(conn(), s["station_id"]) for s in rows}
        return render_template("stations.html", stations=rows, banks=banks, q=q)

    @app.route("/rent", methods=["GET", "POST"])
    @login_required
    def rent():
        if request.method == "POST":
            rid = attempt(lambda: services.rent_power_bank(conn(), g.user["user_id"], request.form.get("qr_code")),
                          "Power bank unlocked. Enjoy! The fee is 2.50 CNY per 20 minutes, capped at 20 CNY per day.")
            if rid: return redirect(url_for("rental"))
        return render_template("rent.html", qr=request.args.get("qr", ""))

    @app.route("/rental")
    @login_required
    def rental():
        r = services.get_active_rental(conn(), g.user["user_id"])
        if not r:
            pending = conn().execute("SELECT * FROM rentals WHERE user_id=? AND status IN ('payment_pending','lost') ORDER BY rental_id DESC",
                                     (g.user["user_id"],)).fetchall()
            return render_template("rental.html", rental=None, pending=pending)
        minutes = services.rental_minutes(r, datetime.now())
        fee = services.fee_for_minutes(minutes)
        stations_ = [s for s in services.list_stations(conn()) if s["free_slots"] > 0]
        return render_template("rental.html", rental=r, minutes=minutes, fee=fee, stations=stations_, pending=[])

    @app.route("/return", methods=["POST"])
    @login_required
    def return_bank():
        res = attempt(lambda: services.return_power_bank(conn(), g.user["user_id"], int(request.form["rental_id"]),
                                                          int(request.form["station_id"])))
        if res:
            return redirect(url_for("pay", rental_id=int(request.form["rental_id"])))
        return redirect(url_for("rental"))

    @app.route("/pay/<int:rental_id>", methods=["GET", "POST"])
    @login_required
    def pay(rental_id):
        r = conn().execute("SELECT * FROM rentals WHERE rental_id=? AND user_id=?", (rental_id, g.user["user_id"])).fetchone()
        if not r: abort(404)
        if request.method == "POST":
            res = attempt(lambda: services.pay_rental(conn(), g.user["user_id"], rental_id, decline=bool(request.form.get("decline"))))
            if res and res["approved"]:
                flash("Payment approved.", "ok"); return redirect(url_for("receipt", rental_id=rental_id))
            if res:
                flash("Payment declined. You cannot rent again until this is paid.", "error")
            return redirect(url_for("pay", rental_id=rental_id))
        return render_template("pay.html", r=r, total=services.rental_total(r))

    @app.route("/receipt/<int:rental_id>")
    @login_required
    def receipt(rental_id):
        r = conn().execute("SELECT * FROM rentals WHERE rental_id=? AND user_id=?", (rental_id, g.user["user_id"])).fetchone()
        p = conn().execute("SELECT * FROM payments WHERE rental_id=? AND status='approved'", (rental_id,)).fetchone()
        if not r or not p: abort(404)
        return render_template("receipt.html", r=r, p=p, total=services.rental_total(r))

    @app.route("/history")
    @login_required
    def history():
        return render_template("history.html", rentals=services.user_rentals(conn(), g.user["user_id"]))

    # ---------- admin ----------
    @app.route("/admin")
    @admin_required
    def admin_dashboard():
        return render_template("admin_dashboard.html", s=services.dashboard_stats(conn()))

    @app.route("/admin/stations", methods=["GET", "POST"])
    @admin_required
    def admin_stations():
        if request.method == "POST":
            attempt(lambda: services.add_station(conn(), request.form.get("name"), request.form.get("area"), request.form.get("slots")),
                    "Station added.")
            return redirect(url_for("admin_stations"))
        return render_template("admin_stations.html", stations=services.list_stations(conn(), only_active=False))

    @app.route("/admin/stations/<int:sid>/edit", methods=["POST"])
    @admin_required
    def admin_station_edit(sid):
        attempt(lambda: services.update_station(conn(), sid, request.form.get("name"), request.form.get("area"), request.form.get("slots")),
                "Station updated.")
        return redirect(url_for("admin_stations"))

    @app.route("/admin/stations/<int:sid>/toggle", methods=["POST"])
    @admin_required
    def admin_station_toggle(sid):
        services.toggle_station(conn(), sid); flash("Station status changed.", "ok")
        return redirect(url_for("admin_stations"))

    @app.route("/admin/banks", methods=["GET", "POST"])
    @admin_required
    def admin_banks():
        if request.method == "POST":
            attempt(lambda: services.add_power_bank(conn(), request.form.get("qr_code"), request.form.get("station_id")), "Power bank added.")
            return redirect(url_for("admin_banks"))
        return render_template("admin_banks.html", banks=services.all_banks(conn()), stations=services.list_stations(conn()))

    @app.route("/admin/banks/<int:bid>/status", methods=["POST"])
    @admin_required
    def admin_bank_status(bid):
        attempt(lambda: services.set_bank_status(conn(), bid, request.form.get("status")), "Status updated.")
        return redirect(url_for("admin_banks"))

    @app.route("/admin/rentals")
    @admin_required
    def admin_rentals():
        status = request.args.get("status", "")
        return render_template("admin_rentals.html", rentals=services.all_rentals(conn(), status or None), status=status)

    @app.route("/admin/overdue")
    @admin_required
    def admin_overdue():
        rows = [r for r in services.all_rentals(conn()) if r["status"] in ("active", "overdue")]
        now = datetime.now()
        rows = [dict(r, minutes=services.rental_minutes(r, now), fee=services.fee_for_minutes(services.rental_minutes(r, now))) for r in rows]
        overdue = [r for r in rows if r["status"] == "overdue"]
        return render_template("admin_overdue.html", overdue=overdue, active=[r for r in rows if r["status"] == "active"])

    @app.route("/admin/check", methods=["POST"])
    @admin_required
    def admin_check():
        res = services.run_overdue_check(conn())
        flash(f"Overdue check done: {res['flagged']} flagged, {res['lost']} marked lost.", "ok")
        return redirect(url_for("admin_overdue"))

    @app.route("/admin/rentals/<int:rid>/<action>", methods=["POST"])
    @admin_required
    def admin_rental_action(rid, action):
        if action == "lost":
            attempt(lambda: services.admin_mark_lost(conn(), rid, g.user["user_id"]), "Marked lost and compensation applied.")
        elif action == "close":
            attempt(lambda: services.admin_close_rental(conn(), rid, g.user["user_id"]), "Rental closed. The user can now pay.")
        elif action == "backdate":
            attempt(lambda: (services.backdate_rental(conn(), rid, request.form.get("hours", 25)),
                             services.run_overdue_check(conn())), "Demo: rental start moved back and overdue check run.")
        else:
            abort(404)
        return redirect(url_for("admin_overdue"))

    return app

if __name__ == "__main__":
    create_app().run(debug=True)
