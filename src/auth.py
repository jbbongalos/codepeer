"""Password hashing for CodePeer, using bcrypt."""

import bcrypt


def hash_password(plain: str) -> str:
    password_bytes = plain.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain: str, stored_hash: str) -> bool:
    if not stored_hash:
        return False
    try:
        password_bytes = plain.encode("utf-8")
        hash_bytes = stored_hash.encode("utf-8")
        return bcrypt.checkpw(password_bytes, hash_bytes)
    except (ValueError, TypeError):
        return False
