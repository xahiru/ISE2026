"""Pytest coverage for the Campus Crunch account, RBAC and admin extension.

Run from the fastfood folder:
    python -m pytest -q
"""

import sqlite3
import sys
from pathlib import Path

import pytest
from werkzeug.security import check_password_hash, generate_password_hash

# Make "app.py" and "seed.py" importable when pytest is launched from the
# project root or from the tests folder.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app import app as flask_app  # noqa: E402
from seed import initialize_database  # noqa: E402


@pytest.fixture()
def db_path(tmp_path):
    path = tmp_path / "test_campus_crunch.db"
    initialize_database(path)
    return path


@pytest.fixture()
def client(db_path):
    flask_app.config.update(
        TESTING=True,
        DATABASE=str(db_path),
        SECRET_KEY="pytest-secret-key",
        MAX_CONTENT_LENGTH=4 * 1024 * 1024,
    )
    with flask_app.test_client() as test_client:
        yield test_client


def csrf(client):
    """A GET request creates the session token; return it for form posts."""
    client.get("/menu")
    with client.session_transaction() as session:
        return session["csrf_token"]


def post(client, path, data, **kwargs):
    data = dict(data)
    data["csrf_token"] = csrf(client)
    return client.post(path, data=data, **kwargs)


def post_json(client, path, payload):
    return client.post(
        path,
        json=payload,
        headers={"X-CSRF-Token": csrf(client)},
    )


def login(client, identifier, password, staff=False):
    path = "/staff/login" if staff else "/login"
    field = "username" if staff else "identifier"
    return post(client, path, {field: identifier, "password": password})


def create_customer(db_path, username, email):
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.execute(
            """
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, 'customer')
            """,
            (username, email, generate_password_hash("password123")),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def create_order(db_path, user_id, status="Received", customer_name="Test Customer"):
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.execute(
            """
            INSERT INTO orders
                (customer_name, order_type, address, user_id, subtotal,
                 delivery_fee, tax, discount, promo_code, total,
                 kitchen_note, cutlery, payment_status, status)
            VALUES (?, 'delivery', '12 Test Street, Lahore', ?, 42, 0, 7, 0,
                    NULL, 49, '', 1, 'Paid', ?)
            """,
            (customer_name, user_id, status),
        )
        order_id = cursor.lastrowid
        connection.execute(
            """
            INSERT INTO order_items
                (order_id, menu_item_id, quantity, customisation, price)
            VALUES (?, 1, 1, 'Medium', 36)
            """,
            (order_id,),
        )
        connection.commit()
        return order_id
    finally:
        connection.close()


def get_user_id(db_path, username):
    connection = sqlite3.connect(db_path)
    try:
        row = connection.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()
        return row[0]
    finally:
        connection.close()


def get_order(db_path, order_id):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    try:
        return connection.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------

def test_register_success_creates_hashed_customer(client, db_path):
    response = post(client, "/register", {
        "username": "newstudent",
        "email": "newstudent@example.com",
        "password": "secret123",
        "confirm_password": "secret123",
    })
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/my-orders")

    connection = sqlite3.connect(db_path)
    row = connection.execute(
        "SELECT username, email, password_hash, role FROM users WHERE username = ?",
        ("newstudent",),
    ).fetchone()
    connection.close()

    assert row is not None
    assert row[1] == "newstudent@example.com"
    assert row[3] == "customer"
    assert row[2] != "secret123"
    assert check_password_hash(row[2], "secret123")


def test_duplicate_username_is_rejected(client):
    response = post(client, "/register", {
        "username": "customer1",
        "email": "different@example.com",
        "password": "secret123",
        "confirm_password": "secret123",
    })
    assert response.status_code == 200
    assert b"username is already taken" in response.data


def test_wrong_password_is_rejected(client):
    response = post(client, "/login", {
        "identifier": "customer1",
        "password": "not-the-password",
    })
    assert response.status_code == 200
    assert b"Incorrect username/email or password" in response.data


# ---------------------------------------------------------------------------
# Role-based access control
# ---------------------------------------------------------------------------

def test_customer_is_blocked_from_staff_and_admin(client, db_path):
    login(client, "customer1", "customer123")
    assert client.get("/admin/dashboard").status_code == 403
    assert client.get("/staff").status_code == 403


def test_staff_can_open_staff_but_not_admin(client, db_path):
    login(client, "staff", "staff123", staff=True)
    assert client.get("/staff").status_code == 200
    assert client.get("/admin/dashboard").status_code == 403


def test_admin_can_open_staff_and_admin(client, db_path):
    login(client, "admin", "admin123", staff=True)
    assert client.get("/admin/dashboard").status_code == 200
    assert client.get("/admin/menu").status_code == 200
    assert client.get("/staff").status_code == 200


# ---------------------------------------------------------------------------
# Customer cancellation
# ---------------------------------------------------------------------------

def test_customer_cancels_received_order(client, db_path):
    user_id = get_user_id(db_path, "customer1")
    order_id = create_order(db_path, user_id, status="Received")
    login(client, "customer1", "customer123")

    response = post(client, f"/orders/{order_id}/cancel", {"next": "/my-orders"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"cancelled" in response.data

    order = get_order(db_path, order_id)
    assert order["status"] == "Cancelled"
    assert order["payment_status"] == "Refunded"


def test_customer_cannot_cancel_preparing_order(client, db_path):
    user_id = get_user_id(db_path, "customer1")
    order_id = create_order(db_path, user_id, status="Preparing")
    login(client, "customer1", "customer123")

    response = post(client, f"/orders/{order_id}/cancel", {"next": "/my-orders"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"can no longer be cancelled" in response.data

    order = get_order(db_path, order_id)
    assert order["status"] == "Preparing"
    assert order["payment_status"] == "Paid"


def test_customer_cannot_cancel_someone_elses_order(client, db_path):
    owner_id = get_user_id(db_path, "customer1")
    order_id = create_order(db_path, owner_id, status="Received")
    create_customer(db_path, "customer2", "customer2@example.com")
    login(client, "customer2", "password123")

    response = post(client, f"/orders/{order_id}/cancel", {"next": "/my-orders"})
    assert response.status_code == 403

    order = get_order(db_path, order_id)
    assert order["status"] == "Received"


# ---------------------------------------------------------------------------
# Staff workflow
# ---------------------------------------------------------------------------

def test_staff_cannot_skip_order_status(client, db_path):
    user_id = get_user_id(db_path, "customer1")
    order_id = create_order(db_path, user_id, status="Received")
    login(client, "staff", "staff123", staff=True)

    # The extra "status" field is deliberately ignored by the route.
    response = post(
        client,
        f"/staff/orders/{order_id}/advance",
        {"status": "Completed"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    order = get_order(db_path, order_id)
    assert order["status"] == "Preparing"
    assert order["status"] != "Completed"


# ---------------------------------------------------------------------------
# Order history and admin validation
# ---------------------------------------------------------------------------

def test_order_history_shows_only_the_logged_in_customers_orders(client, db_path):
    owner_id = get_user_id(db_path, "customer1")
    other_id = create_customer(db_path, "customer2", "customer2@example.com")
    own_order = create_order(db_path, owner_id, customer_name="Own Customer")
    other_order = create_order(db_path, other_id, customer_name="Other Customer")
    login(client, "customer1", "customer123")

    response = client.get("/my-orders")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert f"Order #{own_order}" in html
    assert f"Order #{other_order}" not in html


def test_admin_cannot_add_negative_price(client, db_path):
    connection = sqlite3.connect(db_path)
    before = connection.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0]
    connection.close()

    login(client, "admin", "admin123", staff=True)
    response = post(client, "/admin/menu/add", {
        "name": "Invalid Dish",
        "category": "Burgers",
        "description": "Should never be saved",
        "price": "-5",
        "available": "on",
    })
    assert response.status_code == 200
    assert b"Price must be a positive number" in response.data

    connection = sqlite3.connect(db_path)
    after = connection.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0]
    connection.close()
    assert before == after


def test_unavailable_items_are_hidden_from_customer_menu(client, db_path):
    connection = sqlite3.connect(db_path)
    connection.execute("UPDATE menu_items SET available = 0 WHERE id = 1")
    connection.commit()
    connection.close()

    response = client.get("/api/menu")
    data = response.get_json()
    item_ids = [
        item["id"]
        for section in data["sections"]
        for item in section["items"]
    ]
    assert 1 not in item_ids


def test_csrf_is_required_for_state_changing_requests(client):
    # No CSRF token on this request.
    response = client.post("/api/cart/add", json={
        "item_id": 1, "quantity": 1, "size": "Medium", "extras": []
    })
    assert response.status_code == 400
