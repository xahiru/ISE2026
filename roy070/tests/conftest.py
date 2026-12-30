"""PostgreSQL integration fixtures. Tests never use SQLite for banking behavior."""

from datetime import datetime, timezone
from decimal import Decimal
import time
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import Account, LedgerEntry, User
from app.security import hash_password


@pytest.fixture(scope="session", autouse=True)
def postgres_schema():
    if engine.dialect.name != "postgresql":
        pytest.skip("FINN integration tests require PostgreSQL")
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(postgres_schema):
    with engine.begin() as connection:
        connection.execute(text(
            "TRUNCATE TABLE assistant_messages, assistant_conversations, statement_transactions, statement_imports, login_attempts, operation_challenges, notifications, "
            "ledger_entries, transfers, beneficiaries, api_sessions, accounts, "
            "system_limits, audit_log, users RESTART IDENTITY CASCADE"
        ))
    with SessionLocal() as db:
        alice = User(
            email="alice@example.com", full_name="Alice Example",
            password_hash=hash_password("Alice-FINN-Password-2026"),
            firebase_uid="alice-firebase-uid", email_verified=True,
            role="customer", status="active",
        )
        bob = User(
            email="bob@example.com", full_name="Bob Example",
            password_hash=hash_password("Bob-FINN-Password-2026"),
            firebase_uid="bob-firebase-uid", email_verified=True,
            role="customer", status="active",
        )
        admin = User(
            email="admin@example.com", full_name="FINN Test Administrator",
            password_hash=hash_password("Admin-FINN-Password-2026"),
            firebase_uid="admin-firebase-uid", email_verified=True,
            role="admin", status="active",
        )
        db.add_all([alice, bob, admin])
        db.flush()
        alice_account = Account(
            owner_id=alice.id, account_number="622200000000000001",
            account_type="savings", currency="CNY", balance=Decimal("15000.00"),
            daily_limit=Decimal("50000.00"), status="active",
        )
        bob_account = Account(
            owner_id=bob.id, account_number="622200000000000002",
            account_type="savings", currency="CNY", balance=Decimal("5000.00"),
            daily_limit=Decimal("50000.00"), status="active",
        )
        db.add_all([alice_account, bob_account])
        db.flush()
        db.add_all([
            LedgerEntry(
                transfer_id=None, account_id=alice_account.id,
                amount=alice_account.balance, balance_after=alice_account.balance,
                entry_type="opening", memo="Test opening balance",
            ),
            LedgerEntry(
                transfer_id=None, account_id=bob_account.id,
                amount=bob_account.balance, balance_after=bob_account.balance,
                entry_type="opening", memo="Test opening balance",
            ),
        ])
        db.commit()
    with TestClient(app) as test_client:
        yield test_client
