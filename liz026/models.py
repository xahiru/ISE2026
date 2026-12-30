
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


# ==========================================
# USER MODEL
# Admin, Receptionist, Doctor accounts
# ==========================================

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(80), unique=True, nullable=False
    )

    email = db.Column(
        db.String(120), unique=True, nullable=False
    )

    password_hash = db.Column(
        db.String(255), nullable=False
    )

    role = db.Column(
        db.String(20), nullable=False
    )

    patient_id = db.Column(
        db.Integer,
        db.ForeignKey("patient.id"),
        nullable=True
    )

    is_active = db.Column(
        db.Boolean, default=True, nullable=False
    )

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    patient = db.relationship(
        "Patient",
        foreign_keys=[patient_id],
        uselist=False
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"


# ==========================================
# PATIENT MODEL
# ==========================================

class Patient(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    patient_code = db.Column(
        db.String(20), unique=True, nullable=False
    )

    full_name = db.Column(
        db.String(120), nullable=False
    )

    gender = db.Column(
        db.String(20), nullable=False
    )

    date_of_birth = db.Column(
        db.Date, nullable=True
    )

    phone = db.Column(
        db.String(20), nullable=False
    )

    address = db.Column(
        db.String(255), nullable=True
    )

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    def __repr__(self):
        return f"<Patient {self.full_name}>"


# ==========================================
# DEPARTMENT MODEL
# ==========================================

class Department(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    department_name = db.Column(
        db.String(100), unique=True, nullable=False
    )

    description = db.Column(
        db.String(255), nullable=True
    )

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    doctors = db.relationship(
        "Doctor", back_populates="department"
    )

    def __repr__(self):
        return f"<Department {self.department_name}>"


# ==========================================
# DOCTOR MODEL
# ==========================================

class Doctor(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    doctor_code = db.Column(
        db.String(20), unique=True, nullable=False
    )

    full_name = db.Column(
        db.String(120), nullable=False
    )

    specialization = db.Column(
        db.String(100), nullable=False
    )

    phone = db.Column(
        db.String(20), nullable=False
    )

    email = db.Column(
        db.String(120), unique=True, nullable=False
    )

    department_id = db.Column(
        db.Integer,
        db.ForeignKey("department.id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    department = db.relationship(
        "Department", back_populates="doctors"
    )

    def __repr__(self):
        return f"<Doctor {self.full_name}>"


# ==========================================
# APPOINTMENT MODEL
# ==========================================

class Appointment(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    appointment_code = db.Column(
        db.String(20), unique=True, nullable=False
    )

    patient_id = db.Column(
        db.Integer,
        db.ForeignKey("patient.id"),
        nullable=False
    )

    doctor_id = db.Column(
        db.Integer,
        db.ForeignKey("doctor.id"),
        nullable=False
    )

    appointment_date = db.Column(
        db.Date, nullable=False
    )

    appointment_time = db.Column(
        db.String(10), nullable=False
    )

    status = db.Column(
        db.String(20), default="Scheduled", nullable=False
    )

    reason = db.Column(
        db.String(255), nullable=True
    )

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    patient = db.relationship("Patient")
    doctor = db.relationship("Doctor")

    def __repr__(self):
        return f"<Appointment {self.appointment_code}>"


# ==========================================
# MEDICAL RECORD MODEL
# ==========================================

class MedicalRecord(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    record_code = db.Column(
        db.String(20), unique=True, nullable=False
    )

    patient_id = db.Column(
        db.Integer,
        db.ForeignKey("patient.id"),
        nullable=False
    )

    doctor_id = db.Column(
        db.Integer,
        db.ForeignKey("doctor.id"),
        nullable=False
    )

    appointment_id = db.Column(
        db.Integer,
        db.ForeignKey("appointment.id"),
        nullable=True
    )

    diagnosis = db.Column(
        db.String(255), nullable=False
    )

    symptoms = db.Column(
        db.Text, nullable=True
    )

    treatment = db.Column(
        db.Text, nullable=True
    )

    notes = db.Column(
        db.Text, nullable=True
    )

    record_date = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    patient = db.relationship("Patient")
    doctor = db.relationship("Doctor")
    appointment = db.relationship("Appointment")

    def __repr__(self):
        return f"<MedicalRecord {self.record_code}>"

# ==========================================
# PRESCRIPTION MODEL
# ==========================================

class Prescription(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    prescription_code = db.Column(
        db.String(20), unique=True, nullable=False
    )

    patient_id = db.Column(
        db.Integer, db.ForeignKey("patient.id"), nullable=False
    )

    doctor_id = db.Column(
        db.Integer, db.ForeignKey("doctor.id"), nullable=False
    )

    medical_record_id = db.Column(
        db.Integer, db.ForeignKey("medical_record.id"), nullable=True
    )

    medicine_name = db.Column(db.String(150), nullable=False)

    dosage = db.Column(db.String(100), nullable=False)

    frequency = db.Column(db.String(100), nullable=False)

    duration = db.Column(db.String(100), nullable=False)

    instructions = db.Column(db.Text, nullable=True)

    prescription_date = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    patient = db.relationship("Patient")

    doctor = db.relationship("Doctor")

    medical_record = db.relationship("MedicalRecord")

    def __repr__(self):
        return f"<Prescription {self.prescription_code}>"


# ==========================================
# BILL MODEL
# ==========================================

class Bill(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    bill_code = db.Column(
        db.String(30),
        unique=True,
        nullable=False
    )

    patient_id = db.Column(
        db.Integer,
        db.ForeignKey("patient.id"),
        nullable=False
    )

    appointment_id = db.Column(
        db.Integer,
        db.ForeignKey("appointment.id"),
        nullable=True
    )

    total_amount = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    paid_amount = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=0
    )

    payment_status = db.Column(
        db.String(20),
        nullable=False,
        default="Unpaid"
    )

    description = db.Column(db.Text, nullable=True)

    bill_date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    patient = db.relationship("Patient")

    appointment = db.relationship("Appointment")

    def __repr__(self):
        return f"<Bill {self.bill_code}>"

