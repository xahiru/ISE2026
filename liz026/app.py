import os
from flask import Flask, redirect, url_for

from extensions import db, login_manager

from models import (
    User,
    Patient,
    Doctor,
    Department,
    Appointment,
    MedicalRecord,
    Prescription
)

from routes.auth import auth
from routes.patients import patients
from routes.doctors import doctors
from routes.departments import departments
from routes.appointments import appointments
from routes.medical_records import medical_records
from routes.prescriptions import prescriptions
from routes.billing import billing


app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "dev-key-change-before-production"
)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///hospital.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


db.init_app(app)
login_manager.init_app(app)

login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# Register application modules
app.register_blueprint(auth)
app.register_blueprint(patients)
app.register_blueprint(doctors)
app.register_blueprint(departments)
app.register_blueprint(appointments)
app.register_blueprint(medical_records)
app.register_blueprint(prescriptions)
app.register_blueprint(billing)


@app.route("/")
def home():
    return redirect(url_for("auth.login"))


# Create database tables if they do not already exist
with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)

