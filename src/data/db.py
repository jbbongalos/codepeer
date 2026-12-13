"""Database connection and schema setup for CodePeer."""

import os
import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def get_data_dir() -> Path:
    """Return the user data folder, outside the source code."""
    base = os.environ.get("FLET_APP_STORAGE_DATA")
    folder = Path(base) if base else Path.home() / ".codepeer"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def connect(db_path: str | None = None) -> sqlite3.Connection:
    """Open a connection with foreign keys enforced and rows as dictionaries."""
    path = db_path or str(get_data_dir() / "codepeer.db")
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    create_schema(conn)
    _migrate(conn)
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Create all tables if they do not exist yet."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()


def _migrate(conn: sqlite3.Connection) -> None:
    """Apply lightweight, idempotent migrations for older databases."""
    cols = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    if "password_hash" not in cols:
        conn.execute(
            "ALTER TABLE users ADD COLUMN password_hash TEXT NOT NULL DEFAULT ''"
        )
    # RBAC role + login lockout columns.
    if "role" not in cols:
        conn.execute(
            "ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'student'"
        )
    if "failed_login_attempts" not in cols:
        conn.execute(
            "ALTER TABLE users ADD COLUMN failed_login_attempts "
            "INTEGER NOT NULL DEFAULT 0"
        )
    if "locked_until" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN locked_until TEXT")
    if "session_token" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN session_token TEXT")
    if "session_expires" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN session_expires TEXT")
    if "email_encrypted" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN email_encrypted TEXT")
    if "email_hmac" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN email_hmac TEXT")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_hmac "
        "ON users(email_hmac)"
    )
    conn.commit()
    _backfill_email_blind_index(conn)


def _backfill_email_blind_index(conn: sqlite3.Connection) -> None:
    """Replace legacy plaintext emails with blind-index placeholders.

    Best-effort: rows keep working via plaintext fallback lookup when
    keys are unavailable (login backfills them lazily instead).
    """
    try:
        rows = conn.execute(
            "SELECT id, email FROM users WHERE email_hmac IS NULL "
            "AND email NOT LIKE '%@redacted.invalid'"
        ).fetchall()
        if not rows:
            return
        try:
            from src.security import crypto
        except ImportError:
            from security import crypto  # type: ignore
        keys = crypto.load_keys()
        for user_id, plaintext in rows:
            blind = crypto.compute_hmac(
                keys["audit_key"], (plaintext or "").strip().lower()
            )
            conn.execute(
                "UPDATE users SET email = ?, email_hmac = ? WHERE id = ?",
                (f"u-{blind[:24]}@redacted.invalid", blind, user_id),
            )
        conn.commit()
    except Exception:  # noqa: BLE001, S110 - migration is best-effort here
        pass


def _load_fernet(db_path=None):
    """Load the field-encryption Fernet using the app keys."""
    try:
        from src.security import crypto
    except ImportError:
        from security import crypto  # type: ignore
    return crypto.get_fernet(crypto.load_keys(db_path))


def backup_database(db_path: str | None = None, backup_path: str | None = None) -> Path:
    """Create an encrypted backup of the SQLite DB.

    The sqlite backup is written to a temporary plaintext file, then
    Fernet-encrypted to the destination; the plaintext temp is removed.
    Returns the (encrypted) backup path.
    """
    source = Path(db_path) if db_path else get_data_dir() / "codepeer.db"
    if backup_path:
        dest = Path(backup_path)
    else:
        dest = source.with_name(f"codepeer.backup-{int(source.stat().st_mtime)}.db")
    dest.parent.mkdir(parents=True, exist_ok=True)

    tmp_plain = dest.with_suffix(dest.suffix + ".tmp-plain")
    src_conn = sqlite3.connect(str(source))
    dest_conn = sqlite3.connect(str(tmp_plain))
    try:
        src_conn.backup(dest_conn)
    finally:
        dest_conn.close()
        src_conn.close()
    try:
        encrypted = _load_fernet(str(source)).encrypt(tmp_plain.read_bytes())
        dest.write_bytes(encrypted)
    finally:
        tmp_plain.unlink(missing_ok=True)
    return dest


def restore_database(backup_path: str, db_path: str | None = None) -> bool:
    """Restore database from a backup file.

    Overwrites the current DB file. Caller must ensure no open connections.
    Returns True on success.
    """
    dest = Path(db_path) if db_path else get_data_dir() / "codepeer.db"
    src = Path(backup_path)
    if not src.exists():
        raise FileNotFoundError(f"Backup file not found: {src}")
    # Encrypted backups (current format) are decrypted to a temp file;
    # legacy plaintext backups are used as-is.
    raw = src.read_bytes()
    plain_path = src
    tmp_plain = None
    try:
        from cryptography.fernet import InvalidToken

        try:
            plain = _load_fernet(str(dest)).decrypt(raw)
        except InvalidToken:
            plain = None  # legacy plaintext backup
        if plain is not None:
            tmp_plain = dest.with_suffix(dest.suffix + ".tmp-plain")
            tmp_plain.write_bytes(plain)
            plain_path = tmp_plain
        # Use backup API to restore consistently
        src_conn = sqlite3.connect(str(plain_path))
        dest_conn = sqlite3.connect(str(dest))
        try:
            src_conn.backup(dest_conn)
            dest_conn.commit()
        finally:
            dest_conn.close()
            src_conn.close()
        return True
    finally:
        if tmp_plain is not None:
            tmp_plain.unlink(missing_ok=True)
