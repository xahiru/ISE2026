"""Seed deterministic synthetic FINN demonstration accounts and transfer history."""

from decimal import Decimal
from sqlalchemy import select
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.models import Account, LedgerEntry, SystemLimit, Transfer, User
from app.security import hash_password
from app.services.audit import append_audit


def main() -> None:
    if get_settings().app_env.lower() == "production":
        raise SystemExit("Refusing to seed a production database")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.scalar(select(User.id).limit(1)):
            raise SystemExit("Database is not empty. Use scripts/reset_demo.py only on a disposable demo database.")
        settings = get_settings()
        admin_password = settings.seed_admin_password
        customer_password = settings.seed_customer_password
        if len(admin_password) < 12 or len(customer_password) < 12:
            raise SystemExit("Set SEED_ADMIN_PASSWORD and SEED_CUSTOMER_PASSWORD to at least 12 characters")
        admin = User(email=settings.seed_admin_email.lower(),
                     full_name="FINN Demo Administrator", password_hash=hash_password(admin_password),
                     email_verified=True, role="admin", status="active")
        alice = User(email=settings.seed_alice_email.lower(), full_name="Alice Example",
                     password_hash=hash_password(customer_password), email_verified=True,
                     firebase_uid=None, role="customer", status="active")
        bob = User(email=settings.seed_bob_email.lower(), full_name="Bob Example",
                   password_hash=hash_password(customer_password), email_verified=True,
                   firebase_uid=None, role="customer", status="active")
        db.add_all([admin, alice, bob])
        db.flush()
        accounts = [
            Account(owner_id=alice.id, account_number="622200000000000001", account_type="savings",
                    currency=get_settings().currency, balance=Decimal("30000.00"), daily_limit=Decimal("50000.00")),
            Account(owner_id=alice.id, account_number="622200000000000002", account_type="current",
                    currency=get_settings().currency, balance=Decimal("20000.00"), daily_limit=Decimal("50000.00")),
            Account(owner_id=bob.id, account_number="622200000000000003", account_type="savings",
                    currency=get_settings().currency, balance=Decimal("15000.00"), daily_limit=Decimal("50000.00")),
        ]
        db.add_all(accounts)
        db.flush()
        for account in accounts:
            db.add(LedgerEntry(transfer_id=None, account_id=account.id, amount=account.balance,
                               balance_after=account.balance, entry_type="opening", memo="Synthetic opening balance"))
        balances = {a.id: a.balance for a in accounts}
        owners = {accounts[0].id: alice.id, accounts[1].id: alice.id, accounts[2].id: bob.id}
        # Fifteen internal demo movements. Amounts stay below the verification threshold.
        pairs = [(accounts[i % 3], accounts[(i + 1) % 3]) for i in range(15)]
        for index, (source, destination) in enumerate(pairs, start=1):
            amount = Decimal("25.00") + Decimal(index * 5)
            balances[source.id] -= amount
            balances[destination.id] += amount
            transfer = Transfer(
                reference=f"FNNDEMO{index:05d}", created_by=owners[source.id],
                source_account_id=source.id, destination_account_id=destination.id,
                amount=amount, currency=source.currency, description=f"Demo transfer {index}",
                idempotency_key=f"seed-demo-transfer-{index:04d}", status="completed",
            )
            db.add(transfer)
            db.flush()
            db.add_all([
                LedgerEntry(transfer_id=transfer.id, account_id=source.id, amount=-amount,
                            balance_after=balances[source.id], entry_type="transfer", memo=transfer.description),
                LedgerEntry(transfer_id=transfer.id, account_id=destination.id, amount=amount,
                            balance_after=balances[destination.id], entry_type="transfer", memo=transfer.description),
            ])
        for account in accounts:
            account.balance = balances[account.id]
        default_limits = {
            "per_transaction_limit": get_settings().transfer_per_transaction_limit,
            "daily_limit": get_settings().transfer_daily_limit,
            "email_verification_threshold": get_settings().transfer_email_verification_threshold,
        }
        for key, value in default_limits.items():
            db.add(SystemLimit(key=key, value=value))
        append_audit(db, actor_id=admin.id, event_type="demo.seeded", entity_type="system",
                     details={"users": 3, "accounts": 3, "transfers": 15, "synthetic": True})
        db.commit()
        print("FINN demo data created: 1 admin, 2 customers, 3 accounts, 15 transfers.")
        print("Admin:", admin.email)
        print("Customer A:", alice.email)
        print("Customer B:", bob.email)
        print("Alice savings account:", accounts[0].account_number)
        print("Alice current account:", accounts[1].account_number)
        print("Bob savings account:", accounts[2].account_number)
        print("These account numbers are synthetic and only for local demonstration.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()