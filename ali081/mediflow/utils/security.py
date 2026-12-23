"""Password hashing helpers (wrap Werkzeug; never store plaintext)."""

import hashlib

from werkzeug.security import check_password_hash, generate_password_hash

# scrypt where the Python build supports it, otherwise PBKDF2-SHA256.
_METHOD = "scrypt" if hasattr(hashlib, "scrypt") else "pbkdf2:sha256:600000"


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")
    return generate_password_hash(password, method=_METHOD)


def verify_password(stored_hash: str, password: str) -> bool:
    if not stored_hash or not password:
        return False
    try:
        return check_password_hash(stored_hash, password)
    except (ValueError, TypeError):
        return False
