"""Import all model classes for routes and migration metadata."""

from .appointment import Appointment
from .billing import Invoice, Payment
from .clinical import Consultation, Prescription
from .hospital import Department, DoctorProfile, DoctorSlot, PatientProfile
from .role import Role
from .user import User

__all__ = [
    "Appointment",
    "Invoice",
    "Payment",
    "Consultation",
    "Prescription",
    "Department",
    "DoctorProfile",
    "DoctorSlot",
    "PatientProfile",
    "Role",
    "User",
]
