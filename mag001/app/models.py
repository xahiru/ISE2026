import random
from werkzeug.security import generate_password_hash

from .db import execute, query_one, query_all, get_db


def create_user(username, full_name, password, initial_deposit=0.0):
    password_hash = generate_password_hash(password)
    cur = execute(
        "INSERT INTO users (username, full_name, password_hash) VALUES (?, ?, ?)",
        (username, full_name, password_hash),
    )
    user_id = cur.lastrowid
    account_number = generate_account_number()
    # ensure uniqueness in rare collision cases
    while query_one("SELECT id FROM accounts WHERE account_number = ?", (account_number,)):
        account_number = generate_account_number()
    execute(
        "INSERT INTO accounts (user_id, account_number, balance) VALUES (?, ?, ?)",
        (user_id, account_number, float(initial_deposit)),
    )
    account = get_account_by_user_id(user_id)
    if float(initial_deposit) > 0:
        execute(
            """
            INSERT INTO transactions (sender_account_id, recipient_account_id, amount, type, description)
            VALUES (NULL, ?, ?, 'DEPOSIT', ?)
            """,
            (account["id"], float(initial_deposit), "Initial deposit"),
        )
    return user_id


def generate_account_number():
    return "10" + "".join(str(random.randint(0, 9)) for _ in range(8))


def get_user_by_username(username):
    return query_one("SELECT * FROM users WHERE username = ?", (username,))


def get_user_by_id(user_id):
    return query_one("SELECT * FROM users WHERE id = ?", (user_id,))


def get_account_by_user_id(user_id):
    return query_one("SELECT * FROM accounts WHERE user_id = ?", (user_id,))


def get_account_by_number(account_number):
    return query_one("SELECT * FROM accounts WHERE account_number = ?", (account_number,))


def get_account_by_id(account_id):
    return query_one("SELECT * FROM accounts WHERE id = ?", (account_id,))


def get_transactions_for_account(account_id, limit=50):
    return query_all(
        """
        SELECT t.*,
               sa.account_number AS sender_account_number,
               ra.account_number AS recipient_account_number
        FROM transactions t
        LEFT JOIN accounts sa ON sa.id = t.sender_account_id
        LEFT JOIN accounts ra ON ra.id = t.recipient_account_id
        WHERE (t.type IN ('TRANSFER_IN', 'DEPOSIT') AND t.recipient_account_id = ?)
           OR (t.type = 'TRANSFER_OUT' AND t.sender_account_id = ?)
        ORDER BY t.created_at DESC, t.id DESC
        LIMIT ?
        """,
        (account_id, account_id, limit),
    )


def get_beneficiaries(user_id):
    return query_all(
        """
        SELECT b.*, a.user_id AS beneficiary_user_id
        FROM beneficiaries b
        LEFT JOIN accounts a ON a.account_number = b.beneficiary_account_number
        WHERE b.user_id = ?
        ORDER BY b.created_at DESC, b.id DESC
        """,
        (user_id,),
    )


def get_beneficiary_for_user(user_id, beneficiary_id):
    return query_one(
        "SELECT * FROM beneficiaries WHERE id = ? AND user_id = ?",
        (beneficiary_id, user_id),
    )


def add_beneficiary(user_id, name, account_number):
    return execute(
        """
        INSERT INTO beneficiaries (user_id, beneficiary_name, beneficiary_account_number)
        VALUES (?, ?, ?)
        """,
        (user_id, name, account_number),
    )


def remove_beneficiary(user_id, beneficiary_id):
    return execute(
        "DELETE FROM beneficiaries WHERE id = ? AND user_id = ?",
        (beneficiary_id, user_id),
    )


def _post_transfer(db, sender, recipient, amount, description_out):
    """Apply balance changes and write both ledger rows. Caller commits."""
    db.execute(
        "UPDATE accounts SET balance = balance - ? WHERE id = ?",
        (amount, sender["id"]),
    )
    db.execute(
        "UPDATE accounts SET balance = balance + ? WHERE id = ?",
        (amount, recipient["id"]),
    )
    description_in = f"Transfer from {sender['account_number']}"
    db.execute(
        """
        INSERT INTO transactions (sender_account_id, recipient_account_id, amount, type, description)
        VALUES (?, ?, ?, 'TRANSFER_OUT', ?)
        """,
        (sender["id"], recipient["id"], amount, description_out),
    )
    db.execute(
        """
        INSERT INTO transactions (sender_account_id, recipient_account_id, amount, type, description)
        VALUES (?, ?, ?, 'TRANSFER_IN', ?)
        """,
        (sender["id"], recipient["id"], amount, description_in),
    )


def transfer_funds(sender_user_id, beneficiary_id, amount):
    """Transfer to a saved beneficiary atomically. Returns (ok, message)."""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return False, "Amount must be a valid number."
    if amount <= 0:
        return False, "Amount must be greater than zero."

    db = get_db()
    try:
        db.execute("BEGIN")
        sender = db.execute(
            "SELECT * FROM accounts WHERE user_id = ?", (sender_user_id,)
        ).fetchone()
        if sender is None:
            db.execute("ROLLBACK")
            return False, "Sender account not found."

        beneficiary = db.execute(
            "SELECT * FROM beneficiaries WHERE id = ? AND user_id = ?",
            (beneficiary_id, sender_user_id),
        ).fetchone()
        if beneficiary is None:
            db.execute("ROLLBACK")
            return False, "Beneficiary not found."

        recipient = db.execute(
            "SELECT * FROM accounts WHERE account_number = ?",
            (beneficiary["beneficiary_account_number"],),
        ).fetchone()
        if recipient is None:
            db.execute("ROLLBACK")
            return False, "Recipient account does not exist in the system."
        if recipient["id"] == sender["id"]:
            db.execute("ROLLBACK")
            return False, "You cannot transfer money to your own account."

        if sender["balance"] < amount:
            db.execute("ROLLBACK")
            return False, "Insufficient funds."

        description_out = (
            f"Transfer to {beneficiary['beneficiary_name']} "
            f"({recipient['account_number']})"
        )
        _post_transfer(db, sender, recipient, amount, description_out)
        db.execute("COMMIT")
        return True, "Transfer completed successfully."
    except Exception:
        db.execute("ROLLBACK")
        raise


def transfer_to_account(sender_user_id, account_number, amount):
    """Transfer directly to an account number atomically. Returns (ok, message)."""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return False, "Amount must be a valid number."
    if amount <= 0:
        return False, "Amount must be greater than zero."

    db = get_db()
    try:
        db.execute("BEGIN")
        sender = db.execute(
            "SELECT * FROM accounts WHERE user_id = ?", (sender_user_id,)
        ).fetchone()
        if sender is None:
            db.execute("ROLLBACK")
            return False, "Sender account not found."

        recipient = db.execute(
            """
            SELECT a.*, u.full_name AS holder_name
            FROM accounts a
            JOIN users u ON u.id = a.user_id
            WHERE a.account_number = ?
            """,
            (account_number,),
        ).fetchone()
        if recipient is None:
            db.execute("ROLLBACK")
            return False, "Recipient account does not exist in the system."
        if recipient["id"] == sender["id"]:
            db.execute("ROLLBACK")
            return False, "You cannot transfer money to your own account."

        if sender["balance"] < amount:
            db.execute("ROLLBACK")
            return False, "Insufficient funds."

        description_out = (
            f"Transfer to {recipient['holder_name']} "
            f"({recipient['account_number']})"
        )
        _post_transfer(db, sender, recipient, amount, description_out)
        db.execute("COMMIT")
        return True, "Transfer completed successfully."
    except Exception:
        db.execute("ROLLBACK")
        raise


def deposit_funds(user_id, amount, description="Deposit"):
    """Add money to the user's account atomically. Returns (ok, message)."""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return False, "Amount must be a valid number."
    if amount <= 0:
        return False, "Amount must be greater than zero."

    db = get_db()
    try:
        db.execute("BEGIN")
        account = db.execute(
            "SELECT * FROM accounts WHERE user_id = ?", (user_id,)
        ).fetchone()
        if account is None:
            db.execute("ROLLBACK")
            return False, "Account not found."

        db.execute(
            "UPDATE accounts SET balance = balance + ? WHERE id = ?",
            (amount, account["id"]),
        )
        db.execute(
            """
            INSERT INTO transactions (sender_account_id, recipient_account_id, amount, type, description)
            VALUES (NULL, ?, ?, 'DEPOSIT', ?)
            """,
            (account["id"], amount, description),
        )
        db.execute("COMMIT")
        return True, f"Deposit of ${amount:,.2f} completed successfully."
    except Exception:
        db.execute("ROLLBACK")
        raise
