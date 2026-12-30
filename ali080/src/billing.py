"""Billing helpers (FR-19, FR-20, FR-21, FR-22)."""


def create_bill(db, appointment_id, consultation_fee):
    """FR-19: the bill is created automatically when a visit is recorded."""
    db.execute(
        "INSERT INTO bills (appointment_id, consultation_fee, other_charges, amount) VALUES (?, ?, 0, ?)",
        (appointment_id, consultation_fee, consultation_fee))


def parse_money(text):
    """A non-negative amount with 2 decimals, or None if the text is not valid."""
    try:
        value = round(float((text or "").strip()), 2)
    except ValueError:
        return None
    if value != value or value < 0 or value > 1_000_000:      # NaN, negative, absurd
        return None
    return value


BILL_SQL = (
    "SELECT b.*, a.appt_date, a.time_slot, a.patient_id, p.full_name AS patient, "
    "d.full_name AS doctor, d.specialty "
    "FROM bills b JOIN appointments a ON a.id = b.appointment_id "
    "JOIN patients p ON p.id = a.patient_id JOIN doctors d ON d.id = a.doctor_id ")


def get_bill(db, bill_id, patient_id=None):
    """One bill with names. Pass patient_id to restrict it to that patient (FR-33)."""
    if patient_id is None:
        return db.execute(BILL_SQL + "WHERE b.id = ?", (bill_id,)).fetchone()
    return db.execute(BILL_SQL + "WHERE b.id = ? AND a.patient_id = ?", (bill_id, patient_id)).fetchone()
