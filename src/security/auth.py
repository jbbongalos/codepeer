"""Authentication service: password policy and login with lockout.

Behavior:
- bcrypt hashing (re-exported from src.auth.py, the single hashing module)
- password policy: at least 12 characters, common-password blocklist,
  and the bcrypt 72-byte limit handled explicitly instead of crashing
- lockout after MAX_FAILED_LOGINS consecutive failures
- generic error message for every failure, so unknown emails and wrong
  passwords are indistinguishable (prevents account enumeration)
- inactive (deactivated) accounts cannot log in
- successful login resets the failed counter and clears any lockout
- an expired lockout clears automatically on the next attempt
- session tokens with expiry, re-validated against the DB

Views call authenticate() instead of querying users directly, so no
view ever runs SQL for login.
"""

import hashlib
import logging
import secrets

if __package__ == "src.security":
    from src.auth import verify_password
    from src.data import repository
    from src.security import audit, crypto
else:  # Running with src/ itself on sys.path
    from auth import verify_password
    from data import repository
    from security import audit, crypto  # type: ignore

logger = logging.getLogger("CodePeer")

MIN_PASSWORD_LENGTH = 12
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15
SESSION_HOURS = 8
GENERIC_LOGIN_ERROR = "Invalid email or password."

# Small built-in blocklist of very common passwords. Case-insensitive,
# whole-password comparison only.
COMMON_PASSWORDS = frozenset(
    {
        "password",
        "password123",
        "123456",
        "12345678",
        "123456789",
        "1234567890",
        "qwerty",
        "qwerty123",
        "letmein",
        "admin",
        "administrator",
        "changeme",
        "welcome",
        "welcome123",
        "codepeer",
        "codepeer123",
    }
)


def hash_session_token(token: str) -> str:
    """Return the SHA-256 digest stored at rest for a session token.

    The plaintext token exists only in memory (the caller's session);
    the database holds this digest, so a leaked DB file cannot be used
    to replay sessions.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AuthenticationError(PermissionError):
    """Raised for every login failure, always with the generic message."""


def validate_password(password: str) -> list[str]:
    """Return a list of policy problems (empty list means acceptable)."""
    if not isinstance(password, str):
        return ["Password must be text."]
    problems: list[str] = []
    if not password.strip():
        problems.append("Password cannot be blank.")
    elif len(password) < MIN_PASSWORD_LENGTH:
        problems.append(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )
    lowered = password.lower()
    digits_stripped = lowered.rstrip("0123456789!@#$%^&*")
    if lowered in COMMON_PASSWORDS or digits_stripped in COMMON_PASSWORDS:
        problems.append("Password is too common. Please choose another one.")
    if len(password.encode("utf-8")) > 72:
        problems.append("Password must be at most 72 bytes long.")
    return problems


def is_locked_out(conn, user: dict) -> bool:
    """Return True if the account is currently locked out."""
    locked_until = user.get("locked_until")
    if not locked_until:
        return False
    row = conn.execute("SELECT datetime('now') AS now").fetchone()
    return locked_until > row["now"]


def authenticate(conn, email: str, password: str) -> dict:
    """Authenticate a login attempt and return the safe public user dict.

    Raises AuthenticationError with the generic message on any failure:
    unknown email, wrong password, inactive account, or active lockout.
    Side effects follow the lockout rules above.
    On success, issues a session token stored in the DB with expiry.
    """
    if not isinstance(email, str) or not isinstance(password, str):
        logger.info("Login failed: malformed credentials")
        raise AuthenticationError(GENERIC_LOGIN_ERROR)
    normalized_email = email.strip().lower()
    user = repository.get_auth_user_by_email(conn, normalized_email)
    if user is None:
        logger.info("Login failed: unknown email")
        raise AuthenticationError(GENERIC_LOGIN_ERROR)

    # Deactivated accounts explain nothing and are never let in.
    if not user["active"]:
        logger.info("Login failed: inactive account user_id=%s", user["id"])
        audit.log_event(
            conn, user["id"], "login_failed", "auth",
            {"reason": "inactive"},
        )
        raise AuthenticationError(GENERIC_LOGIN_ERROR)

    # Clear a lockout whose time has already passed, then re-check.
    repository._clear_expired_lockout(conn, user)
    if is_locked_out(conn, user):
        logger.info("Login failed: account locked user_id=%s", user["id"])
        audit.log_event(
            conn, user["id"], "login_failed", "auth",
            {"reason": "locked"},
        )
        raise AuthenticationError(GENERIC_LOGIN_ERROR)

    if not verify_password(password, user["password_hash"]):
        attempts = (user["failed_login_attempts"] or 0) + 1
        locked_until = None
        if attempts >= MAX_FAILED_LOGINS:
            row = conn.execute(
                "SELECT datetime('now', ? || ' minutes') AS until",
                (str(LOCKOUT_MINUTES),),
            ).fetchone()
            locked_until = row["until"]
            logger.warning(
                "Login failed: user_id=%s locked for %s minutes",
                user["id"],
                LOCKOUT_MINUTES,
            )
        else:
            logger.info(
                "Login failed: wrong password user_id=%s attempts=%s",
                user["id"],
                attempts,
            )
        repository.record_failed_login(conn, user["id"], locked_until)
        audit.log_event(
            conn, user["id"], "login_failed", "auth",
            {"reason": "locked" if locked_until else "wrong_password",
             "failed_attempts": attempts},
        )
        raise AuthenticationError(GENERIC_LOGIN_ERROR)

    repository.reset_login_attempts(conn, user["id"])
    logger.info("Login success: user_id=%s role=%s", user["id"], user["role"])

    # Issue session token; store only its digest at rest.
    token = secrets.token_urlsafe(32)
    conn.execute(
        "UPDATE users SET session_token = ?, session_expires = datetime('now', ? || ' hours') "
        "WHERE id = ?",
        (hash_session_token(token), str(SESSION_HOURS), user["id"]),
    )
    conn.commit()

    audit.log_event(conn, user["id"], "login", "auth", {"user_id": user["id"]})

    # Display email comes from the encrypted copy when present; legacy
    # rows still holding plaintext get backfilled to blind-index storage.
    display_email = user["email"]
    try:
        keys = crypto.load_keys()
        decrypted = crypto.decrypt_field(
            crypto.get_fernet(keys), user.get("email_encrypted")
        )
        if decrypted:
            display_email = decrypted
    except Exception:  # noqa: BLE001, S110 - fall back to stored email
        pass
    if not user.get("email_hmac") and "@redacted.invalid" not in str(display_email):
        repository.set_email_blind_index(conn, user["id"], display_email)

    return {
        "id": user["id"],
        "display_name": user["display_name"],
        "email": display_email,
        "role": user["role"],
        "active": user["active"],
        "session_token": token,
    }


def get_session_user(conn, user_id: int, token: str | None = None) -> dict | None:
    """Re-read the session user from the database.

    Returns None when the user no longer exists or has been deactivated,
    so a stale in-memory session can never keep working.
    """
    if (
        isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or user_id <= 0
        or not isinstance(token, str)
        or not token
    ):
        return None
    user = repository.get_user_by_id(conn, user_id)
    if user is None or not user["active"]:
        return None
    row = conn.execute(
        "SELECT session_token, session_expires FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if (not row or not token or not secrets.compare_digest(row["session_token"] or "", hash_session_token(token))
            or not row["session_expires"]):
        return None
    expiry = conn.execute(
        "SELECT datetime(?) > datetime('now') AS valid", (row["session_expires"],)
    ).fetchone()
    if not expiry or not expiry["valid"]:
        return None
    user["session_token"] = token
    return user
