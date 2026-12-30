"""Business logic for registration and login (FR-01, FR-02).
Routes call these functions. They contain no HTML."""
import math
import re
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from app.config import Config
from app.db import transaction, fetch_one, execute

PHONE_PATTERN = re.compile(r"[0-9]{11}")   # exactly 11 ASCII digits


def validate_registration(role, name, phone, password, plate="", model=""):
    """Check the form values. Return a list of error messages (empty = OK)."""
    errors = []
    if role not in ("PASSENGER", "DRIVER"):          # nobody can self-register as ADMIN
        errors.append("Please choose a valid role.")
    if not name or len(name) > 80:
        errors.append("Name is required (maximum 80 characters).")
    if not PHONE_PATTERN.fullmatch(phone or ""):
        errors.append("Phone number must be exactly 11 digits.")
    if len(password or "") < Config.MIN_PASSWORD_LENGTH:
        errors.append(f"Password must have at least {Config.MIN_PASSWORD_LENGTH} characters.")
    if role == "DRIVER":
        if not plate or len(plate) > 12:
            errors.append("Vehicle plate is required (maximum 12 characters).")
        if not model or len(model) > 50:
            errors.append("Vehicle model is required (maximum 50 characters).")
    return errors


def register_user(role, name, phone, password, plate="", model=""):
    """Create an account. Return (user_id, errors)."""
    errors = validate_registration(role, name, phone, password, plate, model)
    if errors:
        return None, errors

    if fetch_one("SELECT id FROM users WHERE phone = %s", (phone,)):
        return None, ["This phone number is already registered."]

    try:
        # Two inserts must succeed together, so we use one transaction.
        with transaction() as cur:
            cur.execute(
                "INSERT INTO users (role, name, phone, password_hash) VALUES (%s,%s,%s,%s)",
                (role, name, phone, generate_password_hash(password)),  # salted hash (NFR-04)
            )
            user_id = cur.lastrowid
            if role == "DRIVER":
                cur.execute(
                    "INSERT INTO drivers (user_id, vehicle_plate, vehicle_model) "
                    "VALUES (%s,%s,%s)", (user_id, plate, model))
    except mysql.connector.IntegrityError:
        # e.g. two people registered the same phone at the same moment
        return None, ["This phone number is already registered."]
    return user_id, []


def authenticate(phone, password):
    """Check login details. Return (user_dict, None) or (None, error_message)."""
    # NOW() is used inside SQL so the lock time uses one clock only (the database clock).
    user = fetch_one(
        "SELECT id, role, name, password_hash, account_status, failed_attempts, "
        "       (locked_until IS NOT NULL AND locked_until > NOW()) AS is_locked, "
        "       TIMESTAMPDIFF(SECOND, NOW(), locked_until) AS lock_seconds "
        "FROM users WHERE phone = %s", (phone,))

    # Same message for "no such phone" and "wrong password" so nobody can
    # discover which phone numbers are registered.
    generic_error = "Invalid phone number or password."
    if user is None:
        return None, generic_error

    if user["is_locked"]:
        minutes = max(1, math.ceil(user["lock_seconds"] / 60))
        return None, f"Account locked. Try again in {minutes} minute(s)."

    if not check_password_hash(user["password_hash"], password):
        attempts = user["failed_attempts"] + 1
        if attempts >= Config.MAX_FAILED_LOGINS:
            execute("UPDATE users SET failed_attempts = 0, "
                    "locked_until = DATE_ADD(NOW(), INTERVAL %s MINUTE) WHERE id = %s",
                    (Config.LOCK_MINUTES, user["id"]))
            return None, (f"Too many failed attempts. Account locked for "
                          f"{Config.LOCK_MINUTES} minutes.")
        execute("UPDATE users SET failed_attempts = %s WHERE id = %s",
                (attempts, user["id"]))
        return None, generic_error

    if user["account_status"] != "ACTIVE":
        return None, "Your account has been suspended. Please contact support."

    # Success: reset the counters
    execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = %s",
            (user["id"],))
    return user, None
