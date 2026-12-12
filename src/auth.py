"""Password hashing for CodePeer, using bcrypt."""

import bcrypt


def hash_password(plain: str) -> str:
    """Hash a password with bcrypt.

    Passwords longer than 72 bytes are rejected explicitly so callers
    can enforce the policy (security.auth.validate_password) instead of
    crashing inside bcrypt.
    """
    password_bytes = plain.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Password must be at most 72 bytes long.")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain: str, stored_hash: str) -> bool:
    """Verify a password against a stored bcrypt hash."""
    if not stored_hash:
        return False
    try:
        password_bytes = plain.encode("utf-8")
        if len(password_bytes) > 72:
            return False
        hash_bytes = stored_hash.encode("utf-8")
        return bcrypt.checkpw(password_bytes, hash_bytes)
    except (ValueError, TypeError):
        return False
