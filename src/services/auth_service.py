"""Application services for account registration and session lifecycle."""

import secrets
from abc import ABC, abstractmethod

if __package__ == "src.services":
    from src.auth import hash_password
    from src.data import repository
    from src.security import audit, crypto
    from src.security.auth import (
        authenticate,
        hash_session_token,
        validate_password,
    )
    from src.services.validation import display_name as validate_display_name
    from src.services.validation import email_address
else:  # Running with src/ itself on sys.path
    from auth import hash_password
    from data import repository
    from security import audit, crypto
    from security.auth import (
        authenticate,
        hash_session_token,
        validate_password,
    )
    from services.validation import display_name as validate_display_name
    from services.validation import email_address


class RegistrationError(ValueError):
    """Raised when registration input is invalid or the address is used."""


def login_user(conn, email: str, password: str) -> dict:
    """Authenticate a user and create an expiring database-backed session."""
    return authenticate(conn, email, password)


def has_registered_users(conn) -> bool:
    """Return True when at least one account exists (first-run check)."""
    return repository.count_users(conn) > 0


def _create_account(conn, display_name, email, password, role):
    """Validate, encrypt, and insert an account with the given role.

    Input validation, password rules, and field encryption are enforced
    here so callers cannot bypass them.
    """
    try:
        name = validate_display_name(display_name)
        address = email_address(email)
    except (TypeError, ValueError) as exc:
        raise RegistrationError(str(exc)) from exc
    password_problems = validate_password(password or "")
    if password_problems:
        raise RegistrationError(password_problems[0])
    if repository.get_user_by_email(conn, address):
        raise RegistrationError("An account with this email already exists.")

    # Keys are loaded before making the account row; missing keys over an
    # existing database fail closed instead of storing unprotected data.
    keys = crypto.load_keys()
    encrypted_email = crypto.encrypt_field(
        crypto.get_fernet(keys), address
    )
    user_id = repository.add_user(
        conn,
        name,
        address,
        hash_password(password),
        role=role,
        email_encrypted=encrypted_email,
    )
    audit.log_event(
        conn,
        user_id,
        "user_registered",
        "user",
        {"user_id": user_id, "role": role},
    )
    return {
        "id": user_id,
        "display_name": name,
        "email": address,
        "role": role,
        "active": True,
    }


class AccountCreator(ABC):
    """Factory Method base defining the secure account-creation workflow."""

    def create(self, conn, display_name: str, email: str, password: str) -> dict:
        """Apply creator-specific gates, then create the fixed-role account."""
        self.validate_creation_context(conn)
        return _create_account(
            conn,
            display_name,
            email,
            password,
            role=self.account_role,
        )

    @property
    @abstractmethod
    def account_role(self) -> str:
        """Role assigned by this creator."""

    def validate_creation_context(self, conn) -> None:
        """Optional policy gate applied before account creation."""


class StudentAccountCreator(AccountCreator):
    """Factory for least-privileged self-registered student accounts."""

    @property
    def account_role(self) -> str:
        return "student"


class FirstAdminAccountCreator(AccountCreator):
    """Factory available only during first-run setup on an empty database."""

    @property
    def account_role(self) -> str:
        return "admin"

    def validate_creation_context(self, conn) -> None:
        if has_registered_users(conn):
            raise RegistrationError("An administrator has already been created.")


def create_first_admin(conn, display_name: str, email: str, password: str) -> dict:
    """Create the administrator on an empty database (first run only)."""
    return FirstAdminAccountCreator().create(conn, display_name, email, password)


def register_account(conn, display_name: str, email: str, password: str) -> dict:
    """Register a regular student account; public sign-up grants no admin role."""
    return StudentAccountCreator().create(conn, display_name, email, password)


def register_user(conn, display_name: str, email: str, password: str) -> dict:
    """Public service name for self-service account registration."""
    return register_account(conn, display_name, email, password)


def logout_account(conn, user_id: int, session_token: str | None) -> bool:
    """Revoke the caller's current database session and audit the event."""
    if (
        isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or user_id <= 0
        or not isinstance(session_token, str)
        or not session_token
    ):
        return False
    current = repository.get_session_credentials(conn, user_id)
    if not current or not current["session_token"]:
        return False
    token_digest = hash_session_token(session_token)
    if not secrets.compare_digest(current["session_token"], token_digest):
        return False
    if not repository.revoke_session(conn, user_id, token_digest):
        return False
    audit.log_event(conn, user_id, "logout", "auth", {"user_id": user_id})
    return True


def demo_account_exists(conn, email: str) -> bool:
    """Return True if an account with ``email`` exists (sign-in hint only).

    Lets the auth view check for seeded demo accounts without importing
    the repository directly.
    """
    return repository.get_user_by_email(conn, (email or "").strip().lower()) is not None


def get_theme_preference(conn, actor_id: int) -> str:
    """Return the actor's saved theme (light/dark), defaulting to light."""
    if not actor_id:
        return "light"
    return repository.get_user_preferences(conn, actor_id)["theme"]


def set_theme_preference(conn, actor_id: int, theme: str) -> str:
    """Save the actor's own theme preference; audited like other actions."""
    if theme not in ("light", "dark"):
        raise ValueError("Theme must be 'light' or 'dark'.")
    if not actor_id:
        raise PermissionError("Sign-in required to save theme preferences.")
    repository.set_user_theme(conn, actor_id, theme)
    audit.log_event(
        conn, actor_id, "theme_changed", "preferences", {"theme": theme}
    )
    return theme


def logout_user(conn, user_id: int, session_token: str | None) -> bool:
    """Public service name for revoking the current user's session."""
    return logout_account(conn, user_id, session_token)
