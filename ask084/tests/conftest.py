"""Shared test helpers.

Unit tests need nothing. Integration tests (test_flow.py) need a MySQL database named
`yunride_test` that the app user can use. Create it once:
    CREATE DATABASE yunride_test CHARACTER SET utf8mb4;
    GRANT ALL ON yunride_test.* TO 'yunride_user'@'localhost';
If it is missing, the integration tests are skipped (not failed)."""
import os
import re
import pytest
import mysql.connector
from werkzeug.security import generate_password_hash
from app import create_app
from app.config import Config

TEST_DB = "yunride_test"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASSWORD = "Test@2026"

# phone numbers used by every test
ADMIN, PASS1, PASS2 = "19900000000", "19900000001", "19900000002"
D1, D2, D3, D4, FAR, PENDING = ("19900000011", "19900000012", "19900000013",
                                "19900000014", "19900000015", "19900000016")
SOUTH_STATION = (24.8886, 102.8606)


def _connect():
    return mysql.connector.connect(host=Config.DB_HOST, user=Config.DB_USER,
                                   password=Config.DB_PASSWORD, database=TEST_DB,
                                   autocommit=True)


def _run_sql_file(conn, path):
    text = open(os.path.join(ROOT, path), encoding="utf-8").read()
    text = re.sub(r"--[^\n]*", "", text)                 # drop comments
    cur = conn.cursor()
    for stmt in text.split(";"):
        stmt = stmt.strip()
        if stmt and not stmt.upper().startswith("USE "):
            cur.execute(stmt)
    cur.close()


class Env:
    """One fresh database + app per test."""

    def __init__(self, app, conn):
        self.app, self.conn = app, conn

    # ----- database shortcuts (direct connection, outside the app) -----
    def rows(self, sql, params=()):
        cur = self.conn.cursor(dictionary=True)
        cur.execute(sql, params)
        out = cur.fetchall()
        cur.close()
        return out

    def one(self, sql, params=()):
        r = self.rows(sql, params)
        return r[0] if r else None

    def run(self, sql, params=()):
        cur = self.conn.cursor()
        cur.execute(sql, params)
        cur.close()

    def uid(self, phone):
        return self.one("SELECT id FROM users WHERE phone=%s", (phone,))["id"]

    def place_id(self, name_part):
        return self.one("SELECT id FROM places WHERE name LIKE %s", (f"%{name_part}%",))["id"]

    def ride(self, ride_id=None):
        if ride_id:
            return self.one("SELECT * FROM rides WHERE id=%s", (ride_id,))
        return self.one("SELECT * FROM rides ORDER BY id DESC LIMIT 1")

    def driver(self, phone):
        return self.one("SELECT * FROM drivers WHERE user_id=%s", (self.uid(phone),))

    def set_online(self, phone, lat=None, lng=None):
        lat, lng = (lat, lng) if lat is not None else SOUTH_STATION
        self.run("UPDATE drivers SET driver_status='ONLINE_AVAILABLE', current_lat=%s, "
                 "current_lng=%s WHERE user_id=%s", (lat, lng, self.uid(phone)))

    # ----- web helpers -----
    def post(self, client, url, data=None):
        with client.session_transaction() as s:           # give the form a valid CSRF token
            s.setdefault("csrf_token", "test-token")
            token = s["csrf_token"]
        return client.post(url, data={**(data or {}), "csrf_token": token})

    def login(self, phone, password=PASSWORD):
        client = self.app.test_client()
        r = self.post(client, "/login", {"phone": phone, "password": password})
        assert r.status_code == 302, r.data
        return client

    def book(self, client, pickup="South Railway", dest="Changshui"):
        return self.post(client, "/passenger/ride/request",
                         {"pickup_id": self.place_id(pickup), "dest_id": self.place_id(dest)})


@pytest.fixture
def env():
    try:
        conn = _connect()
    except mysql.connector.Error:
        pytest.skip("MySQL test database 'yunride_test' is not available")
    _run_sql_file(conn, "sql/schema.sql")
    _run_sql_file(conn, "sql/seed.sql")

    pw_hash = generate_password_hash(PASSWORD)
    cur = conn.cursor()

    def add_user(role, name, phone):
        cur.execute("INSERT INTO users (role,name,phone,password_hash) VALUES (%s,%s,%s,%s)",
                    (role, name, phone, pw_hash))
        return cur.lastrowid

    add_user("ADMIN", "Admin", ADMIN)
    add_user("PASSENGER", "Passenger One", PASS1)
    add_user("PASSENGER", "Passenger Two", PASS2)
    # four approved drivers near South Station, one far away at the airport
    near = [(D1, 24.8886, 102.8606), (D2, 24.8890, 102.8610),
            (D3, 24.9000, 102.8700), (D4, 24.9100, 102.8800)]
    for i, (phone, lat, lng) in enumerate(near, start=1):
        uid = add_user("DRIVER", f"Driver {i}", phone)
        cur.execute("INSERT INTO drivers (user_id, vehicle_plate, vehicle_model, approval_status, "
                    "current_lat, current_lng) VALUES (%s,%s,'Test Car','APPROVED',%s,%s)",
                    (uid, f"YA-T{i:03d}", lat, lng))
    uid = add_user("DRIVER", "Driver Far", FAR)
    cur.execute("INSERT INTO drivers (user_id, vehicle_plate, vehicle_model, approval_status, "
                "current_lat, current_lng) VALUES (%s,'YA-TFAR','Test Car','APPROVED',25.1019,102.9292)",
                (uid,))
    uid = add_user("DRIVER", "Driver Pending", PENDING)
    cur.execute("INSERT INTO drivers (user_id, vehicle_plate, vehicle_model, approval_status, "
                "current_lat, current_lng) VALUES (%s,'YA-TPEN','Test Car','PENDING',24.8886,102.8606)",
                (uid,))
    cur.close()

    app = create_app({"DB_NAME": TEST_DB, "TESTING": True, "SECRET_KEY": "test-secret"})
    yield Env(app, conn)
    conn.close()
