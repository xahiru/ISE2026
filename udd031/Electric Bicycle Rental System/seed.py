"""Fill the database with sample data.

Run it once before a demonstration:  python seed.py
The old ebike.db is deleted first, so every demo starts from the same state.
"""

import os
from datetime import datetime, timedelta

import db
from security import hash_password

# (name, address, capacity)
SAMPLE_STATIONS = [
    ("North Gate", "Chenggong Campus, north gate square", 24),
    ("Library", "Chenggong Campus, next to the library", 18),
    ("Dormitory Area 5", "Chenggong Campus, dormitory building 5", 30),
    ("Metro Station Zeyi", "Zeyi Road metro exit B", 16),
]

# (code, station index, battery)
SAMPLE_BIKES = [
    ("EB-1001", 0, 96),
    ("EB-1002", 0, 88),
    ("EB-1003", 0, 74),
    ("EB-1004", 1, 100),
    ("EB-1005", 1, 62),
    ("EB-1006", 2, 91),
    ("EB-1007", 2, 55),
    ("EB-1008", 2, 8),     # below 10 %, so the "cannot rent" rule can be shown
    ("EB-1009", 3, 99),
    ("EB-1010", 3, 70),
]

# (days ago, hour, rider phone, bike code, minutes, start station, end station)
SAMPLE_RIDES = [
    (6, 8,  "13900000000", "EB-1002", 24, 1, 2),
    (6, 17, "13700000001", "EB-1005", 38, 2, 3),
    (5, 9,  "13700000002", "EB-1006", 12, 3, 3),
    (5, 18, "13900000000", "EB-1003", 52, 1, 4),
    (4, 7,  "13700000001", "EB-1009", 31, 4, 1),
    (3, 12, "13700000002", "EB-1001", 19, 1, 2),
    (3, 19, "13900000000", "EB-1010", 66, 4, 3),
    (2, 8,  "13700000001", "EB-1004", 27, 2, 4),
    (1, 9,  "13700000002", "EB-1006", 15, 3, 2),
    (1, 17, "13900000000", "EB-1002", 44, 2, 1),
    (1, 20, "13700000001", "EB-1009", 33, 4, 4),
    (0, 8,  "13700000002", "EB-1005", 22, 2, 3),
]


def add_users():
    """One administrator and three riders. Passwords are hashed."""
    people = [
        ("System Admin", "13800000000", "admin123", "admin", 0),
        ("Demo Rider", "13900000000", "123456", "user", 50),
        ("Li Wei", "13700000001", "123456", "user", 30),
        ("Chen Yu", "13700000002", "123456", "user", 30),
    ]
    for name, phone, password, role, balance in people:
        db.execute(
            "INSERT INTO users (name, phone, password_hash, role, balance, created_at)"
            " VALUES (?, ?, ?, ?, ?, datetime('now'))",
            (name, phone, hash_password(password), role, balance),
        )


def add_ride_history():
    """Finished rides over the last week, so the dashboard charts have data."""
    riders = {row["phone"]: row["id"] for row in db.query("SELECT id, phone FROM users")}
    bikes = {row["code"]: row["id"] for row in db.query("SELECT id, code FROM bikes")}

    for days_ago, hour, phone, code, minutes, start_station, end_station in SAMPLE_RIDES:
        start = (datetime.now() - timedelta(days=days_ago)).replace(
            hour=hour, minute=0, second=0, microsecond=0)
        end = start + timedelta(minutes=minutes)
        fee = round(((minutes + 29) // 30) * 1.00, 2)     # started half hours

        db.execute(
            "INSERT INTO rentals (user_id, bike_id, start_station_id, end_station_id,"
            " start_time, end_time, minutes, fee, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'completed')",
            (riders[phone], bikes[code], start_station, end_station,
             start.strftime("%Y-%m-%d %H:%M:%S"), end.strftime("%Y-%m-%d %H:%M:%S"),
             minutes, fee),
        )


def main():
    if os.path.exists(db.DB_PATH):
        os.remove(db.DB_PATH)          # start from an empty database
    db.create_tables()

    for name, address, capacity in SAMPLE_STATIONS:
        db.execute("INSERT INTO stations (name, address, capacity) VALUES (?, ?, ?)",
                   (name, address, capacity))

    for code, station_index, battery in SAMPLE_BIKES:
        db.execute(
            "INSERT INTO bikes (code, station_id, battery, status)"
            " VALUES (?, ?, ?, 'available')",
            (code, station_index + 1, battery),
        )

    # one bicycle out of service, to show the maintenance state
    db.execute("UPDATE bikes SET status = 'maintenance' WHERE code = 'EB-1007'")

    add_users()
    add_ride_history()

    print("Database created at:", db.DB_PATH)
    print("4 stations, 10 bicycles, 3 riders, 1 administrator, %d past rides."
          % len(SAMPLE_RIDES))


if __name__ == "__main__":
    main()
