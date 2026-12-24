import sqlite3
import math
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash
from database import create_tables, get_connection

app = Flask(__name__)
app.config["SECRET_KEY"] = "autocare-local-school-project-key"

create_tables()


def get_customers(conn):
    return conn.execute(
        "SELECT id, name FROM customers ORDER BY name"
    ).fetchall()


def get_vehicles(conn):
    return conn.execute("""
        SELECT vehicles.id, customers.name,
               vehicles.brand, vehicles.model,
               vehicles.plate_number
        FROM vehicles
        JOIN customers ON vehicles.customer_id = customers.id
        ORDER BY vehicles.id DESC
    """).fetchall()


def get_appointments(conn):
    return conn.execute("""
        SELECT appointments.id, customers.name,
               vehicles.brand, vehicles.model,
               appointments.service_date,
               appointments.description,
               appointments.status
        FROM appointments
        JOIN customers ON appointments.customer_id = customers.id
        JOIN vehicles ON appointments.vehicle_id = vehicles.id
        ORDER BY appointments.id DESC
    """).fetchall()


def get_available_appointments(conn):
    return conn.execute("""
        SELECT appointments.id, customers.name,
               vehicles.brand, vehicles.model,
               appointments.service_date
        FROM appointments
        JOIN customers ON appointments.customer_id = customers.id
        JOIN vehicles ON appointments.vehicle_id = vehicles.id
        LEFT JOIN repair_orders
        ON appointments.id = repair_orders.appointment_id
        WHERE repair_orders.id IS NULL
    """).fetchall()


def get_repairs(conn):
    return conn.execute("""
        SELECT repair_orders.id, customers.name,
               vehicles.brand, vehicles.model,
               repair_orders.description,
               repair_orders.cost,
               repair_orders.status
        FROM repair_orders
        JOIN appointments
        ON repair_orders.appointment_id = appointments.id
        JOIN customers ON appointments.customer_id = customers.id
        JOIN vehicles ON appointments.vehicle_id = vehicles.id
        ORDER BY repair_orders.id DESC
    """).fetchall()


def delete_record(table, id, page, record_name):
    conn = get_connection()

    try:
        result = conn.execute(
            f"DELETE FROM {table} WHERE id = ?",
            (id,)
        )

        conn.commit()

        if result.rowcount:
            flash(f"{record_name} deleted successfully.", "success")
        else:
            flash(f"{record_name} not found.", "error")

    except sqlite3.IntegrityError:
        conn.rollback()
        flash(
            f"Cannot delete this {record_name.lower()} because linked records exist.",
            "error"
        )

    finally:
        conn.close()

    return redirect(url_for(page))


@app.route("/")
def home():
    conn = get_connection()

    stats = {
        "customers": conn.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0],

        "vehicles": conn.execute(
            "SELECT COUNT(*) FROM vehicles"
        ).fetchone()[0],

        "appointments": conn.execute(
            "SELECT COUNT(*) FROM appointments"
        ).fetchone()[0],

        "repairs": conn.execute(
            "SELECT COUNT(*) FROM repair_orders"
        ).fetchone()[0],

        "mechanics": conn.execute(
            "SELECT COUNT(*) FROM mechanics"
        ).fetchone()[0],

        "parts": conn.execute(
            "SELECT COUNT(*) FROM inventory"
        ).fetchone()[0],

        "invoices": conn.execute(
            "SELECT COUNT(*) FROM invoices"
        ).fetchone()[0]
    }

    repair_status = {
        status: conn.execute(
            "SELECT COUNT(*) FROM repair_orders WHERE status = ?",
            (status,)
        ).fetchone()[0]
        for status in ["Completed", "In Progress", "Pending"]
    }

    inventory_status = {
        "In Stock": conn.execute(
            "SELECT COUNT(*) FROM inventory WHERE quantity > 5"
        ).fetchone()[0],

        "Low Stock": conn.execute(
            "SELECT COUNT(*) FROM inventory WHERE quantity BETWEEN 1 AND 5"
        ).fetchone()[0],

        "Out of Stock": conn.execute(
            "SELECT COUNT(*) FROM inventory WHERE quantity = 0"
        ).fetchone()[0]
    }

    conn.close()

    return render_template(
        "index.html",
        stats=stats,
        repair_status=repair_status,
        inventory_status=inventory_status
    )


@app.route("/customers", methods=["GET", "POST"])
def customers():
    conn = get_connection()

    if request.method == "POST":
        name = request.form["name"].strip()
        phone = request.form["phone"].strip()
        email = request.form["email"].strip()

        if name and phone:
            conn.execute("""
                INSERT INTO customers (name, phone, email)
                VALUES (?, ?, ?)
            """, (name, phone, email))

            conn.commit()
            flash("Customer added successfully.", "success")

        else:
            flash("Name and phone are required.", "error")

        conn.close()
        return redirect(url_for("customers"))

    customer_list = conn.execute(
        "SELECT * FROM customers ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "customers.html",
        customers=customer_list,
        edit_customer=None
    )


@app.route("/customers/edit/<int:id>", methods=["GET", "POST"])
def edit_customer(id):
    conn = get_connection()

    customer = conn.execute(
        "SELECT * FROM customers WHERE id = ?",
        (id,)
    ).fetchone()

    if customer is None:
        conn.close()
        flash("Customer not found.", "error")
        return redirect(url_for("customers"))

    if request.method == "POST":
        name = request.form["name"].strip()
        phone = request.form["phone"].strip()
        email = request.form["email"].strip()

        if not name or not phone:
            conn.close()
            flash("Name and phone are required.", "error")
            return redirect(url_for("edit_customer", id=id))

        conn.execute("""
            UPDATE customers
            SET name = ?, phone = ?, email = ?
            WHERE id = ?
        """, (name, phone, email, id))

        conn.commit()
        conn.close()

        flash("Customer updated successfully.", "success")

        return redirect(url_for("customers"))

    customer_list = conn.execute(
        "SELECT * FROM customers ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "customers.html",
        customers=customer_list,
        edit_customer=customer
    )


@app.route("/customers/delete/<int:id>", methods=["POST"])
def delete_customer(id):
    return delete_record(
        "customers", id, "customers", "Customer"
    )


@app.route("/vehicles", methods=["GET", "POST"])
def vehicles():
    conn = get_connection()

    if request.method == "POST":
        customer_id = request.form["customer_id"]
        brand = request.form["brand"].strip()
        model = request.form["model"].strip()
        plate = request.form["plate"].strip().upper()

        try:
            if not brand or not model or not plate:
                raise ValueError

            conn.execute("""
                INSERT INTO vehicles
                (customer_id, brand, model, plate_number)
                VALUES (?, ?, ?, ?)
            """, (customer_id, brand, model, plate))

            conn.commit()
            flash("Vehicle added successfully.", "success")

        except (sqlite3.IntegrityError, ValueError):
            conn.rollback()
            flash("Invalid details or plate number already exists.", "error")

        conn.close()
        return redirect(url_for("vehicles"))

    customer_list = get_customers(conn)
    vehicle_list = get_vehicles(conn)

    conn.close()

    return render_template(
        "vehicles.html",
        customers=customer_list,
        vehicles=vehicle_list,
        edit_vehicle=None
    )


@app.route("/vehicles/edit/<int:id>", methods=["GET", "POST"])
def edit_vehicle(id):
    conn = get_connection()

    vehicle = conn.execute("""
        SELECT id, customer_id, brand, model, plate_number
        FROM vehicles WHERE id = ?
    """, (id,)).fetchone()

    if vehicle is None:
        conn.close()
        flash("Vehicle not found.", "error")
        return redirect(url_for("vehicles"))

    if request.method == "POST":

        try:
            customer_id = int(request.form["customer_id"])
            brand = request.form["brand"].strip()
            model = request.form["model"].strip()
            plate = request.form["plate"].strip().upper()

            if not brand or not model or not plate:
                raise ValueError

            linked = conn.execute(
                "SELECT id FROM appointments WHERE vehicle_id = ?",
                (id,)
            ).fetchone()

            if linked and customer_id != vehicle[1]:
                conn.close()

                flash(
                    "Cannot change the owner of a vehicle with linked appointments.",
                    "error"
                )

                return redirect(url_for("edit_vehicle", id=id))

            conn.execute("""
                UPDATE vehicles
                SET customer_id = ?, brand = ?,
                    model = ?, plate_number = ?
                WHERE id = ?
            """, (customer_id, brand, model, plate, id))

            conn.commit()
            flash("Vehicle updated successfully.", "success")

        except (sqlite3.IntegrityError, ValueError):
            conn.rollback()
            flash("Invalid details or duplicate plate number.", "error")
            conn.close()
            return redirect(url_for("edit_vehicle", id=id))

        conn.close()
        return redirect(url_for("vehicles"))

    customer_list = get_customers(conn)
    vehicle_list = get_vehicles(conn)

    conn.close()

    return render_template(
        "vehicles.html",
        customers=customer_list,
        vehicles=vehicle_list,
        edit_vehicle=vehicle
    )


@app.route("/vehicles/delete/<int:id>", methods=["POST"])
def delete_vehicle(id):
    return delete_record(
        "vehicles", id, "vehicles", "Vehicle"
    )


@app.route("/appointments", methods=["GET", "POST"])
def appointments():
    conn = get_connection()

    if request.method == "POST":
        vehicle_id = request.form["vehicle_id"]
        service_date = request.form["service_date"]
        description = request.form["description"].strip()

        vehicle = conn.execute(
            "SELECT customer_id FROM vehicles WHERE id = ?",
            (vehicle_id,)
        ).fetchone()

        try:
            date.fromisoformat(service_date)

            if not vehicle:
                raise ValueError

            conn.execute("""
                INSERT INTO appointments
                (customer_id, vehicle_id, service_date, description)
                VALUES (?, ?, ?, ?)
            """, (
                vehicle[0],
                vehicle_id,
                service_date,
                description
            ))

            conn.commit()
            flash("Appointment booked successfully.", "success")

        except (ValueError, sqlite3.IntegrityError):
            conn.rollback()
            flash("Invalid appointment details.", "error")

        conn.close()
        return redirect(url_for("appointments"))

    vehicle_list = get_vehicles(conn)
    appointment_list = get_appointments(conn)

    conn.close()

    return render_template(
        "appointments.html",
        vehicles=vehicle_list,
        appointments=appointment_list,
        edit_appointment=None
    )


@app.route("/appointments/edit/<int:id>", methods=["GET", "POST"])
def edit_appointment(id):
    conn = get_connection()

    appointment = conn.execute("""
        SELECT id, vehicle_id, service_date, description
        FROM appointments WHERE id = ?
    """, (id,)).fetchone()

    if appointment is None:
        conn.close()
        flash("Appointment not found.", "error")
        return redirect(url_for("appointments"))

    if request.method == "POST":

        try:
            vehicle_id = int(request.form["vehicle_id"])
            service_date = request.form["service_date"]
            description = request.form["description"].strip()

            date.fromisoformat(service_date)

            vehicle = conn.execute(
                "SELECT customer_id FROM vehicles WHERE id = ?",
                (vehicle_id,)
            ).fetchone()

            if not vehicle:
                raise ValueError

            linked = conn.execute(
                "SELECT id FROM repair_orders WHERE appointment_id = ?",
                (id,)
            ).fetchone()

            if linked and vehicle_id != appointment[1]:
                conn.close()

                flash(
                    "Cannot change the vehicle of an appointment with a repair order.",
                    "error"
                )

                return redirect(url_for("edit_appointment", id=id))

            conn.execute("""
                UPDATE appointments
                SET customer_id = ?, vehicle_id = ?,
                    service_date = ?, description = ?
                WHERE id = ?
            """, (
                vehicle[0],
                vehicle_id,
                service_date,
                description,
                id
            ))

            conn.commit()
            flash("Appointment updated successfully.", "success")

        except (ValueError, sqlite3.IntegrityError):
            conn.rollback()
            conn.close()
            flash("Invalid appointment details.", "error")
            return redirect(url_for("edit_appointment", id=id))

        conn.close()
        return redirect(url_for("appointments"))

    vehicle_list = get_vehicles(conn)
    appointment_list = get_appointments(conn)

    conn.close()

    return render_template(
        "appointments.html",
        vehicles=vehicle_list,
        appointments=appointment_list,
        edit_appointment=appointment
    )


@app.route("/appointments/delete/<int:id>", methods=["POST"])
def delete_appointment(id):
    return delete_record(
        "appointments", id, "appointments", "Appointment"
    )


@app.route("/repairs", methods=["GET", "POST"])
def repairs():
    conn = get_connection()

    if request.method == "POST":

        try:
            appointment_id = request.form["appointment_id"]
            description = request.form["description"].strip()
            cost = float(request.form["cost"])

            if not description or not math.isfinite(cost) or cost < 0:
                raise ValueError

            conn.execute("""
                INSERT INTO repair_orders
                (appointment_id, description, cost)
                VALUES (?, ?, ?)
            """, (appointment_id, description, cost))

            conn.execute("""
                UPDATE appointments
                SET status = 'Pending'
                WHERE id = ?
            """, (appointment_id,))

            conn.commit()
            flash("Repair order created successfully.", "success")

        except (sqlite3.IntegrityError, ValueError):
            conn.rollback()

            flash(
                "Invalid details or appointment already has a repair order.",
                "error"
            )

        conn.close()
        return redirect(url_for("repairs"))

    available_appointments = get_available_appointments(conn)
    repair_list = get_repairs(conn)

    conn.close()

    return render_template(
        "repairs.html",
        appointments=available_appointments,
        repairs=repair_list,
        edit_repair=None
    )


@app.route("/repairs/edit/<int:id>", methods=["GET", "POST"])
def edit_repair(id):
    conn = get_connection()

    repair = conn.execute("""
        SELECT id, description, cost
        FROM repair_orders WHERE id = ?
    """, (id,)).fetchone()

    if repair is None:
        conn.close()
        flash("Repair order not found.", "error")
        return redirect(url_for("repairs"))

    if request.method == "POST":

        try:
            description = request.form["description"].strip()
            cost = float(request.form["cost"])

            if not description or not math.isfinite(cost) or cost < 0:
                raise ValueError

            invoice = conn.execute(
                "SELECT id FROM invoices WHERE repair_id = ?",
                (id,)
            ).fetchone()

            if invoice and cost != repair[2]:
                conn.close()

                flash(
                    "Cannot change the cost of a repair with an existing invoice.",
                    "error"
                )

                return redirect(url_for("edit_repair", id=id))

            conn.execute("""
                UPDATE repair_orders
                SET description = ?, cost = ?
                WHERE id = ?
            """, (description, cost, id))

            conn.commit()
            flash("Repair order updated successfully.", "success")

        except (ValueError, sqlite3.IntegrityError):
            conn.rollback()
            conn.close()
            flash("Invalid repair details.", "error")
            return redirect(url_for("edit_repair", id=id))

        conn.close()
        return redirect(url_for("repairs"))

    available_appointments = get_available_appointments(conn)
    repair_list = get_repairs(conn)

    conn.close()

    return render_template(
        "repairs.html",
        appointments=available_appointments,
        repairs=repair_list,
        edit_repair=repair
    )


@app.route("/repairs/update/<int:id>", methods=["POST"])
def update_repair(id):
    status = request.form["status"]

    if status not in ["Pending", "In Progress", "Completed"]:
        flash("Invalid repair status.", "error")
        return redirect(url_for("repairs"))

    conn = get_connection()

    repair = conn.execute(
        "SELECT appointment_id FROM repair_orders WHERE id = ?",
        (id,)
    ).fetchone()

    if not repair:
        conn.close()
        flash("Repair order not found.", "error")
        return redirect(url_for("repairs"))

    invoice = conn.execute(
        "SELECT id FROM invoices WHERE repair_id = ?",
        (id,)
    ).fetchone()

    if invoice and status != "Completed":
        conn.close()

        flash(
            "A repair with an existing invoice must remain completed.",
            "error"
        )

        return redirect(url_for("repairs"))

    conn.execute("""
        UPDATE repair_orders
        SET status = ?
        WHERE id = ?
    """, (status, id))

    conn.execute("""
        UPDATE appointments
        SET status = ?
        WHERE id = ?
    """, (status, repair[0]))

    conn.commit()
    conn.close()

    flash("Repair status updated successfully.", "success")

    return redirect(url_for("repairs"))


@app.route("/repairs/delete/<int:id>", methods=["POST"])
def delete_repair(id):
    conn = get_connection()

    repair = conn.execute(
        "SELECT appointment_id FROM repair_orders WHERE id = ?",
        (id,)
    ).fetchone()

    if repair is None:
        conn.close()
        flash("Repair order not found.", "error")
        return redirect(url_for("repairs"))

    try:
        conn.execute(
            "DELETE FROM repair_orders WHERE id = ?",
            (id,)
        )

        conn.execute("""
            UPDATE appointments
            SET status = 'Pending'
            WHERE id = ?
        """, (repair[0],))

        conn.commit()
        flash("Repair order deleted successfully.", "success")

    except sqlite3.IntegrityError:
        conn.rollback()

        flash(
            "Cannot delete this repair because an invoice exists.",
            "error"
        )

    finally:
        conn.close()

    return redirect(url_for("repairs"))


@app.route("/mechanics", methods=["GET", "POST"])
def mechanics():
    conn = get_connection()

    if request.method == "POST":
        name = request.form["name"].strip()
        phone = request.form["phone"].strip()
        specialization = request.form["specialization"].strip()

        if name and phone:
            conn.execute("""
                INSERT INTO mechanics
                (name, phone, specialization)
                VALUES (?, ?, ?)
            """, (name, phone, specialization))

            conn.commit()
            flash("Mechanic added successfully.", "success")

        else:
            flash("Name and phone are required.", "error")

        conn.close()
        return redirect(url_for("mechanics"))

    mechanic_list = conn.execute(
        "SELECT * FROM mechanics ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "mechanics.html",
        mechanics=mechanic_list,
        edit_mechanic=None
    )


@app.route("/mechanics/edit/<int:id>", methods=["GET", "POST"])
def edit_mechanic(id):
    conn = get_connection()

    mechanic = conn.execute(
        "SELECT * FROM mechanics WHERE id = ?",
        (id,)
    ).fetchone()

    if mechanic is None:
        conn.close()
        flash("Mechanic not found.", "error")
        return redirect(url_for("mechanics"))

    if request.method == "POST":
        name = request.form["name"].strip()
        phone = request.form["phone"].strip()
        specialization = request.form["specialization"].strip()

        if not name or not phone:
            conn.close()
            flash("Name and phone are required.", "error")
            return redirect(url_for("edit_mechanic", id=id))

        conn.execute("""
            UPDATE mechanics
            SET name = ?, phone = ?, specialization = ?
            WHERE id = ?
        """, (name, phone, specialization, id))

        conn.commit()
        conn.close()

        flash("Mechanic updated successfully.", "success")

        return redirect(url_for("mechanics"))

    mechanic_list = conn.execute(
        "SELECT * FROM mechanics ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "mechanics.html",
        mechanics=mechanic_list,
        edit_mechanic=mechanic
    )


@app.route("/mechanics/delete/<int:id>", methods=["POST"])
def delete_mechanic(id):
    return delete_record(
        "mechanics", id, "mechanics", "Mechanic"
    )


@app.route("/inventory", methods=["GET", "POST"])
def inventory():
    conn = get_connection()

    if request.method == "POST":

        try:
            name = request.form["part_name"].strip()
            number = request.form["part_number"].strip()
            quantity = int(request.form["quantity"])
            price = float(request.form["price"])

            if not name or not number:
                raise ValueError

            if quantity < 0 or price < 0 or not math.isfinite(price):
                raise ValueError

            conn.execute("""
                INSERT INTO inventory
                (part_name, part_number, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (name, number, quantity, price))

            conn.commit()
            flash("Spare part added successfully.", "success")

        except (ValueError, sqlite3.IntegrityError):
            conn.rollback()

            flash(
                "Invalid details or part number already exists.",
                "error"
            )

        conn.close()
        return redirect(url_for("inventory"))

    parts = conn.execute(
        "SELECT * FROM inventory ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "inventory.html",
        parts=parts,
        edit_part=None
    )


@app.route("/inventory/edit/<int:id>", methods=["GET", "POST"])
def edit_part(id):
    conn = get_connection()

    part = conn.execute(
        "SELECT * FROM inventory WHERE id = ?",
        (id,)
    ).fetchone()

    if part is None:
        conn.close()
        flash("Spare part not found.", "error")
        return redirect(url_for("inventory"))

    if request.method == "POST":

        try:
            name = request.form["part_name"].strip()
            number = request.form["part_number"].strip()
            quantity = int(request.form["quantity"])
            price = float(request.form["price"])

            if not name or not number:
                raise ValueError

            if quantity < 0 or price < 0 or not math.isfinite(price):
                raise ValueError

            conn.execute("""
                UPDATE inventory
                SET part_name = ?, part_number = ?,
                    quantity = ?, price = ?
                WHERE id = ?
            """, (name, number, quantity, price, id))

            conn.commit()
            flash("Spare part updated successfully.", "success")

        except (ValueError, sqlite3.IntegrityError):
            conn.rollback()
            conn.close()

            flash(
                "Invalid details or part number already exists.",
                "error"
            )

            return redirect(url_for("edit_part", id=id))

        conn.close()
        return redirect(url_for("inventory"))

    parts = conn.execute(
        "SELECT * FROM inventory ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "inventory.html",
        parts=parts,
        edit_part=part
    )


@app.route("/inventory/delete/<int:id>", methods=["POST"])
def delete_part(id):
    return delete_record(
        "inventory", id, "inventory", "Spare part"
    )


@app.route("/invoices", methods=["GET", "POST"])
def invoices():
    conn = get_connection()

    if request.method == "POST":
        repair_id = request.form["repair_id"]

        repair = conn.execute("""
            SELECT cost FROM repair_orders
            WHERE id = ? AND status = 'Completed'
        """, (repair_id,)).fetchone()

        if repair:
            try:
                conn.execute("""
                    INSERT INTO invoices
                    (repair_id, invoice_date, total_amount)
                    VALUES (?, ?, ?)
                """, (
                    repair_id,
                    date.today().isoformat(),
                    repair[0]
                ))

                conn.commit()

            except sqlite3.IntegrityError:
                conn.rollback()
                conn.close()

                return "Invoice already exists for this repair."

        conn.close()
        return redirect(url_for("invoices"))

    available_repairs = conn.execute("""
        SELECT repair_orders.id, customers.name,
               vehicles.brand, vehicles.model,
               repair_orders.cost
        FROM repair_orders
        JOIN appointments
        ON repair_orders.appointment_id = appointments.id
        JOIN customers ON appointments.customer_id = customers.id
        JOIN vehicles ON appointments.vehicle_id = vehicles.id
        LEFT JOIN invoices
        ON repair_orders.id = invoices.repair_id
        WHERE invoices.id IS NULL
        AND repair_orders.status = 'Completed'
    """).fetchall()

    invoice_list = conn.execute("""
        SELECT invoices.id, customers.name,
               vehicles.brand, vehicles.model,
               invoices.invoice_date,
               invoices.total_amount,
               invoices.status
        FROM invoices
        JOIN repair_orders
        ON invoices.repair_id = repair_orders.id
        JOIN appointments
        ON repair_orders.appointment_id = appointments.id
        JOIN customers ON appointments.customer_id = customers.id
        JOIN vehicles ON appointments.vehicle_id = vehicles.id
        ORDER BY invoices.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "invoices.html",
        repairs=available_repairs,
        invoices=invoice_list
    )


@app.route("/invoices/update/<int:id>", methods=["POST"])
def update_invoice(id):
    status = request.form["status"]

    if status in ["Paid", "Unpaid"]:
        conn = get_connection()

        conn.execute("""
            UPDATE invoices
            SET status = ?
            WHERE id = ?
        """, (status, id))

        conn.commit()
        conn.close()

    return redirect(url_for("invoices"))


if __name__ == "__main__":
    app.run(debug=True)