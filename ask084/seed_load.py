"""Creates bulk test data for the performance requirements:
   NFR-02: matching with 50 online drivers
   NFR-03: ride history with 1,000 stored rides
Run:     python seed_load.py          (adds the data)
Remove:  python seed_load.py --clean  (deletes only the data this script made)
Load accounts all have phones starting with 188 and the password Load@2026."""
import random
import sys
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from app import create_app
from app.db import get_db

LOAD_PASSENGER = "18899999999"
PASSWORD = "Load@2026"
random.seed(7)                      # same data every time


def clean(cur):
    ids = "SELECT id FROM users WHERE phone LIKE '188%'"
    cur.execute(f"DELETE FROM ratings WHERE passenger_id IN ({ids}) OR driver_id IN ({ids})")
    cur.execute(f"DELETE FROM driver_earnings WHERE driver_id IN ({ids})")
    cur.execute(f"DELETE FROM payments WHERE ride_id IN (SELECT id FROM rides WHERE passenger_id IN ({ids}))")
    cur.execute(f"DELETE FROM ride_offers WHERE driver_id IN ({ids})")
    cur.execute(f"DELETE FROM ride_status_log WHERE ride_id IN (SELECT id FROM rides WHERE passenger_id IN ({ids}))")
    cur.execute(f"DELETE FROM rides WHERE passenger_id IN ({ids})")
    cur.execute(f"DELETE FROM drivers WHERE user_id IN ({ids})")
    cur.execute("DELETE FROM users WHERE phone LIKE '188%'")


app = create_app()
with app.app_context():
    db = get_db()
    cur = db.cursor(dictionary=True)
    if "--clean" in sys.argv:
        clean(cur)
        print("Load data removed.")
        sys.exit(0)

    clean(cur)                                    # start fresh if run twice
    pw = generate_password_hash(PASSWORD)
    cur.execute("INSERT INTO users (role,name,phone,password_hash) VALUES ('PASSENGER','Load Passenger',%s,%s)",
                (LOAD_PASSENGER, pw))
    passenger_id = cur.lastrowid

    driver_ids = []
    for i in range(1, 51):                        # 50 ONLINE drivers around South Station
        cur.execute("INSERT INTO users (role,name,phone,password_hash) VALUES ('DRIVER',%s,%s,%s)",
                    (f"Load Driver {i}", f"188{i:08d}", pw))
        uid = cur.lastrowid
        driver_ids.append(uid)
        cur.execute("INSERT INTO drivers (user_id,vehicle_plate,vehicle_model,approval_status,driver_status,"
                    "current_lat,current_lng) VALUES (%s,%s,'Load Car','APPROVED','ONLINE_AVAILABLE',%s,%s)",
                    (uid, f"YA-L{i:04d}", round(24.8886 + random.uniform(-0.04, 0.04), 6),
                     round(102.8606 + random.uniform(-0.04, 0.04), 6)))

    rides, earnings = [], []
    now = datetime.now()
    for i in range(1000):                         # 1,000 completed and paid rides
        when = now - timedelta(days=random.randint(1, 60), minutes=random.randint(0, 1000))
        km = round(random.uniform(2, 30), 2)
        fare = round(8 + km * 2.30, 2)
        rides.append((passenger_id, random.choice(driver_ids), "Kunming South Railway Station",
                      24.8886, 102.8606, "Changshui Airport", 25.1019, 102.9292, km, 8.00, 2.30,
                      fare, fare, when, when, when, when + timedelta(minutes=20)))
    cur.executemany(
        "INSERT INTO rides (passenger_id,driver_id,pickup_name,pickup_lat,pickup_lng,dest_name,dest_lat,"
        "dest_lng,distance_km,base_fee_used,rate_used,estimated_fare,final_fare,status,payment_status,"
        "requested_at,matched_at,started_at,completed_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
        "'COMPLETED','PAID',%s,%s,%s,%s)", rides)
    cur.execute("SELECT id, driver_id, final_fare FROM rides WHERE passenger_id=%s", (passenger_id,))
    for r in cur.fetchall():
        earnings.append((r["id"], r["driver_id"], round(float(r["final_fare"]) * 0.80, 2)))
    cur.executemany("INSERT INTO driver_earnings (ride_id,driver_id,amount) VALUES (%s,%s,%s)", earnings)
    print("Created 50 online drivers and 1,000 rides for", LOAD_PASSENGER, "/", PASSWORD)
