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
    # IAS Track B1 retrofit: RBAC role + login lockout columns.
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
    conn.commit()


def backup_database(db_path: str | None = None, backup_path: str | None = None) -> Path:
    """Create a backup copy of the SQLite DB (IAS S9).

    Uses sqlite3 backup API for consistency. Returns backup path.
    """
    source = Path(db_path) if db_path else get_data_dir() / "codepeer.db"
    if backup_path:
        dest = Path(backup_path)
    else:
        dest = source.with_name(f"codepeer.backup-{int(source.stat().st_mtime)}.db")
    dest.parent.mkdir(parents=True, exist_ok=True)

    src_conn = sqlite3.connect(str(source))
    dest_conn = sqlite3.connect(str(dest))
    try:
        src_conn.backup(dest_conn)
    finally:
        dest_conn.close()
        src_conn.close()
    return dest


def restore_database(backup_path: str, db_path: str | None = None) -> bool:
    """Restore database from a backup file (IAS S9).

    Overwrites the current DB file. Caller must ensure no open connections.
    Returns True on success.
    """
    dest = Path(db_path) if db_path else get_data_dir() / "codepeer.db"
    src = Path(backup_path)
    if not src.exists():
        raise FileNotFoundError(f"Backup file not found: {src}")
    # Use backup API to restore consistently
    src_conn = sqlite3.connect(str(src))
    dest_conn = sqlite3.connect(str(dest))
    try:
        src_conn.backup(dest_conn)
        dest_conn.commit()
    finally:
        dest_conn.close()
        src_conn.close()
    return True
