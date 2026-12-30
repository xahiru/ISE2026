from flask import redirect, render_template, request, url_for
from flask_login import login_required
from . import allow, db, field, web
from .booking import Reservation, lock_item
from .inventory import Equipment, Laboratory


@web.get("/equipment")
@login_required
def catalog():
    # Combine the name, category and laboratory filters.
    search, category, status = (request.args.get(k, "").strip() for k in ("q", "category", "status"))
    lab_id = request.args.get("lab", type=int)
    # Treat wildcard characters in the search text as part of the equipment name.
    query = Equipment.query.filter(Equipment.name.contains(search, autoescape=True))
    if category:
        query = query.filter_by(category=category)
    if lab_id is not None:
        query = query.filter_by(lab_id=lab_id)
    items = query.order_by(Equipment.name).all()
    # Show the current equipment state, independent of future reservations.
    out = {r[0] for r in db.session.query(Reservation.equipment_id).filter_by(status="Out").all()}
    # Maintenance takes precedence over an outstanding loan when filtering by displayed status.
    states = {i.id: "Maintenance" if i.status == "Maintenance" else "Borrowed" if i.id in out else "Available" for i in items}
    items = [i for i in items if not status or states[i.id] == status]
    categories = [r[0] for r in db.session.query(Equipment.category).distinct().order_by(Equipment.category).all()]
    return render_template("catalog.html", items=items, search=search, category=category, status=status,
                           lab_id=lab_id, labs=Laboratory.query.order_by(Laboratory.name).all(), categories=categories, states=states)


@web.route("/equipment/add", defaults={"item_id": None}, methods=["GET", "POST"])
@web.route("/equipment/<int:item_id>/edit", methods=["GET", "POST"])
def edit_item(item_id):
    allow("Lab Staff", "Admin")
    item = lock_item(item_id) if item_id else Equipment()
    if request.method == "POST":
        lab = db.get_or_404(Laboratory, request.form.get("lab_id", type=int))
        item.lab_id = lab.id
        item.name = field("name", 80)
        item.category = field("category", 60)
        item.description = field("description", 240)
        db.session.add(item)
        db.session.commit()
        return redirect(url_for("web.catalog"))
    return render_template("edit.html", item=item, labs=Laboratory.query.order_by(Laboratory.name).all())
