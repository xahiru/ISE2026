"""Shared helpers for medical records (used by the doctor and patient modules)."""
from datetime import date, datetime


def age_from_dob(dob):
    """Age in years from an ISO date of birth, or None if unknown."""
    try:
        born = datetime.strptime(dob, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
    today = date.today()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def get_records(db, patient_id):
    """All medical records of one patient, newest first, each with its prescriptions."""
    records = db.execute(
        "SELECT r.id, r.diagnosis, r.notes, r.created_at, d.full_name AS doctor, d.specialty "
        "FROM medical_records r JOIN doctors d ON d.id = r.doctor_id "
        "WHERE r.patient_id = ? ORDER BY r.created_at DESC, r.id DESC", (patient_id,)).fetchall()
    result = []
    for r in records:
        meds = db.execute(
            "SELECT medicine, dosage, duration FROM prescriptions WHERE record_id = ? ORDER BY id",
            (r["id"],)).fetchall()
        result.append({"record": r, "prescriptions": meds})
    return result


def log_access(db, user_id, action, patient_id=None):
    """FR-24: remember who viewed or changed a record (or managed an account), and when."""
    db.execute("INSERT INTO audit_log (user_id, action, patient_id, timestamp) VALUES (?, ?, ?, ?)",
               (user_id, action, patient_id, datetime.now().isoformat(timespec="seconds")))
