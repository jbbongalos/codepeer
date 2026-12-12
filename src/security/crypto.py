"""Field encryption and key handling for CodePeer (IAS S7, combined guide 5.2).

Keys come from the environment first (CODEPEER_FIELD_KEY,
CODEPEER_AUDIT_KEY, CODEPEER_TOKEN_SECRET). On a true first run (no
database yet) keys are generated and saved to ``codepeer.key`` in the
user data folder, separate from the database file. Afterwards the app
fails closed: a missing key over existing data stops startup and no new
key is ever created over old data, because encrypted fields and the
audit chain would become unverifiable.

Confidential fields (classified in docs/security_design.md):
- ``users.email_encrypted``  -- Fernet-encrypted email address
- audit log details          -- HMAC-SHA256 integrity key
"""

import base64
import hashlib
import hmac
import os
import secrets
import sqlite3
from pathlib import Path

from cryptography.fernet import Fernet


class CryptoKeyError(RuntimeError):
    """Raised when a required key is missing over existing data."""


def _data_key_path(db_path=None) -> Path:
    """Return the key-file path next to the database."""
    if db_path and db_path != ":memory:":
        return Path(db_path).with_name("codepeer.key")
    base = os.environ.get("FLET_APP_STORAGE_DATA")
    folder = Path(base) if base else Path.home() / ".codepeer"
    return folder / "codepeer.key"


def _read_key_file(path: Path) -> dict:
    """Read the JSON-ish key file (one KEY=value per line)."""
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


def _database_exists(db_path=None) -> bool:
    """Return True when a real database file already exists."""
    if db_path:
        if db_path == ":memory:":
            return False
        return Path(db_path).exists()
    base = os.environ.get("FLET_APP_STORAGE_DATA")
    folder = Path(base) if base else Path.home() / ".codepeer"
    return (folder / "codepeer.db").exists()


def _database_has_data(db_path=None) -> bool:
    """Return True when the DB holds data that keys actually protect.

    That means any Fernet-encrypted field (users.email_encrypted) or any
    audit-log row. Two legacy cases therefore still count as first run
    and may safely generate keys:
    - a just-created schema-only database (first-run probe), and
    - a pre-encryption database with plaintext users but no encrypted
      fields and no audit rows yet (nothing would be orphaned).
    Once encrypted data or audit entries exist, a missing key fails
    closed. Unreadable DB -> assume protected data (fail closed).
    """
    if db_path and db_path != ":memory:":
        path = Path(db_path)
    else:
        base = os.environ.get("FLET_APP_STORAGE_DATA")
        folder = Path(base) if base else Path.home() / ".codepeer"
        path = folder / "codepeer.db"
    if not path.exists():
        return False
    try:
        conn = sqlite3.connect(str(path))
        try:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
            if "audit_log" in tables:
                count = conn.execute(
                    "SELECT COUNT(*) FROM audit_log"
                ).fetchone()[0]
                if count:
                    return True
            if "users" in tables:
                columns = {
                    row[1]
                    for row in conn.execute(
                        "PRAGMA table_info(users)"
                    ).fetchall()
                }
                if "email_encrypted" in columns:
                    count = conn.execute(
                        "SELECT COUNT(*) FROM users "
                        "WHERE email_encrypted IS NOT NULL "
                        "AND email_encrypted != ''"
                    ).fetchone()[0]
                    if count:
                        return True
            return False
        finally:
            conn.close()
    except sqlite3.Error:
        return True


def load_keys(db_path=None) -> dict:
    """Load all keys, generating them only on a true first run.

    Returns a dict with ``field_key`` (Fernet key bytes), ``audit_key``
    (bytes) and ``token_secret`` (bytes). Raises CryptoKeyError when a
    key is missing and a database already exists (fail closed, S5.2).
    """
    env_field = os.environ.get("CODEPEER_FIELD_KEY")
    env_audit = os.environ.get("CODEPEER_AUDIT_KEY")
    env_token = os.environ.get("CODEPEER_TOKEN_SECRET")
    if env_field and env_audit:
        field_key = env_field.encode()
        audit_key = env_audit.encode()
        token_secret = (env_token or env_audit).encode()
        return _validate(field_key, audit_key, token_secret)

    key_path = _data_key_path(db_path)
    stored = _read_key_file(key_path)
    if env_field:
        stored["CODEPEER_FIELD_KEY"] = env_field
    if env_audit:
        stored["CODEPEER_AUDIT_KEY"] = env_audit
    if env_token:
        stored["CODEPEER_TOKEN_SECRET"] = env_token

    if stored.get("CODEPEER_FIELD_KEY") and stored.get("CODEPEER_AUDIT_KEY"):
        token = stored.get("CODEPEER_TOKEN_SECRET") or stored["CODEPEER_AUDIT_KEY"]
        return _validate(
            stored["CODEPEER_FIELD_KEY"].encode(),
            stored["CODEPEER_AUDIT_KEY"].encode(),
            token.encode(),
        )

    if _database_exists(db_path) and _database_has_data(db_path):
        raise CryptoKeyError(
            "CodePeer keys are missing but a database already exists. "
            "Refusing to invent new keys over existing data. Restore "
            "codepeer.key (or set CODEPEER_FIELD_KEY / CODEPEER_AUDIT_KEY) "
            "and restart."
        )

    # True first run: generate keys and save them, alone, in the data folder.
    field_key = Fernet.generate_key()
    audit_key = base64.urlsafe_b64encode(secrets.token_bytes(32))
    token_secret = base64.urlsafe_b64encode(secrets.token_bytes(32))
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(
        "CODEPEER_FIELD_KEY=" + field_key.decode() + "\n"
        + "CODEPEER_AUDIT_KEY=" + audit_key.decode() + "\n"
        + "CODEPEER_TOKEN_SECRET=" + token_secret.decode() + "\n",
        encoding="utf-8",
    )
    return _validate(field_key, audit_key, token_secret)


def _validate(field_key: bytes, audit_key: bytes, token_secret: bytes) -> dict:
    """Check that the field key is a usable Fernet key."""
    try:
        Fernet(field_key)
    except (ValueError, TypeError) as exc:
        raise CryptoKeyError("Invalid CODEPEER_FIELD_KEY (not a Fernet key).") from exc
    return {
        "field_key": field_key,
        "audit_key": audit_key,
        "token_secret": token_secret,
    }


def get_fernet(keys: dict) -> Fernet:
    """Return a Fernet cipher for the loaded keys."""
    return Fernet(keys["field_key"])


def encrypt_field(fernet: Fernet, plaintext: str) -> str:
    """Encrypt one field value, returning a storable token string."""
    return fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_field(fernet: Fernet, token: str | None) -> str | None:
    """Decrypt one field value; returns None for missing/bad tokens."""
    if not token:
        return None
    try:
        return fernet.decrypt(token.encode("utf-8")).decode("utf-8")
    except Exception:  # noqa: BLE001 - wrong key/tampered value must not crash views
        return None


def compute_hmac(audit_key: bytes, message: str) -> str:
    """Return the HMAC-SHA256 hex digest of a message (audit chain)."""
    return hmac.new(audit_key, message.encode("utf-8"), hashlib.sha256).hexdigest()


def mask_email(email: str | None) -> str:
    """Mask an email for display to non-owners: a***@e***.com style."""
    if not email or "@" not in email:
        return "***"
    local, _, domain = email.partition("@")
    masked_local = (local[:1] + "***") if local else "***"
    if "." in domain:
        host, _, tld = domain.rpartition(".")
        masked_host = (host[:1] + "***") if host else "***"
        return f"{masked_local}@{masked_host}.{tld}"
    return f"{masked_local}@***"
