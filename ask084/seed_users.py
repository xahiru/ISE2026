"""Creates demo accounts. Safe to run twice: existing phones are skipped.
Run:  python seed_users.py"""
from werkzeug.security import generate_password_hash
from app import create_app
from app.db import fetch_one, execute
from app.services.auth_service import register_user

ADMIN = ("19900000000", "Admin Zhang", "Admin@2026")

PASSENGERS = [
    ("19900000001", "Passenger Li Na",    "Pass@2026"),
    ("19900000002", "Passenger Wang Tao", "Pass@2026"),
]

# phone, name, password, plate, model, start lat, start lng
DRIVERS = [
    ("19900000011", "Driver Chen Hao", "Drive@2026", "YA-1A001", "BYD Qin",       24.8300, 102.8550),
    ("19900000012", "Driver Zhao Min", "Drive@2026", "YA-1A002", "Geely Emgrand", 24.8890, 102.8610),
    ("19900000013", "Driver Yang Fei", "Drive@2026", "YA-1A003", "Toyota Camry",  25.0470, 102.7030),
    ("19900000014", "Driver Liu Yang", "Drive@2026", "YA-1A004", "VW Lavida",     25.1020, 102.9290),
]
PENDING_DRIVER = ("19900000015", "Driver Pending Xu", "Drive@2026", "YA-1A005", "Honda Fit")


def exists(phone):
    return fetch_one("SELECT id FROM users WHERE phone = %s", (phone,)) is not None


app = create_app()
with app.app_context():
    if not exists(ADMIN[0]):
        execute("INSERT INTO users (role, name, phone, password_hash) VALUES ('ADMIN',%s,%s,%s)",
                (ADMIN[1], ADMIN[0], generate_password_hash(ADMIN[2])))
        print("Created admin", ADMIN[0])

    for phone, name, pw in PASSENGERS:
        if not exists(phone):
            register_user("PASSENGER", name, phone, pw)
            print("Created passenger", phone)

    for phone, name, pw, plate, model, lat, lng in DRIVERS:
        if not exists(phone):
            uid, errors = register_user("DRIVER", name, phone, pw, plate, model)
            execute("UPDATE drivers SET approval_status='APPROVED', current_lat=%s, "
                    "current_lng=%s WHERE user_id=%s", (lat, lng, uid))
            print("Created approved driver", phone)

    phone, name, pw, plate, model = PENDING_DRIVER
    if not exists(phone):
        register_user("DRIVER", name, phone, pw, plate, model)
        print("Created pending driver", phone)

print("Done.")
