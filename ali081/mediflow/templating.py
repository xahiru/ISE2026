"""Template globals and filters."""

from flask_login import current_user

from .utils.time import clinic_today, format_clinic


def register_template_helpers(app):
    app.jinja_env.filters["clinic_time"] = format_clinic

    @app.context_processor
    def inject_globals():
        nav = ()
        if current_user.is_authenticated:
            role = current_user.role.name
            links = [
                dict(label="Doctors", icon="stethoscope", endpoint="hospital.doctors"),
                dict(
                    label="Doctor availability", icon="calendar", endpoint="hospital.availability"
                ),
            ]
            if role == "administrator":
                links.extend(
                    [
                        dict(label="Staff Management", icon="users", endpoint="hospital.staff"),
                        dict(
                            label="Departments", icon="building", endpoint="hospital.departments"
                        ),
                    ]
                )
            if role == "receptionist":
                links.append(dict(label="Patients", icon="users", endpoint="hospital.patients"))
            if role == "patient":
                links.append(
                    dict(label="My patient profile", icon="user", endpoint="hospital.my_profile")
                )
            if role in ("patient", "doctor", "receptionist"):
                links.append(
                    dict(label="Appointments", icon="calendar", endpoint="appointments.index")
                )
            if role in ("doctor", "patient"):
                links.append(
                    dict(
                        label="Consultations" if role == "doctor" else "Medical records",
                        icon="file",
                        endpoint="clinical.index",
                    )
                )
            if role in ("patient", "receptionist", "administrator"):
                links.append(dict(label="Billing", icon="receipt", endpoint="billing.index"))
            nav = (("Workspace", tuple(links)),)
        return {
            "app_name": app.config["APP_NAME"],
            "app_tagline": app.config["APP_TAGLINE"],
            "currency": app.config["CURRENCY"],
            "clinic_timezone": app.config["CLINIC_TIMEZONE"],
            "nav_sections": nav,
            "clinic_date": clinic_today().strftime("%d %b %Y"),
        }
