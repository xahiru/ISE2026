"""Password hashing.

Only the SHA-256 hash of a password is stored, so opening the database file
does not show anybody's password.
"""

import hashlib


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def check_password(password, password_hash):
    """True when the typed password matches the stored hash."""
    return hash_password(password) == password_hash
