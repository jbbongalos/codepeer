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

    # Auto-create schema if tables don't exist
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    if not cursor.fetchone():
        create_schema(conn)

    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Create all tables if they do not exist yet."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()
