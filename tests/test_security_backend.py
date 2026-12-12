"""Tests for the IAS Track B1 security backend (RBAC + login lockout).

Covers guide items: S2 (policy, lockout, generic errors, active check),
S3/S4 (permissions are data, read fresh from the DB), and the migration
of pre-RBAC databases. The full role x permission matrix lives in
tests/test_authz_matrix.py (T suite) once every protected operation is
routed through the service gate.
"""

import sqlite3

import pytest

from src.auth import hash_password
from src.data.db import connect, create_schema
from src.data.repository import (
    add_user,
    get_auth_user_by_email,
    get_user_permissions,
    set_user_role,
)
from src.security.auth import (
    GENERIC_LOGIN_ERROR,
    AuthenticationError,
    authenticate,
    validate_password,
)
from src.security.rbac import ALL_PERMISSIONS, has_permission

STRONG = "Ana-strong-pass-2026"


def make_conn():
    """Create a fresh in-memory database for each test."""
    conn = connect(":memory:")
    create_schema(conn)
    return conn


def make_user(conn, email="ana@example.com", role="student"):
    return add_user(conn, "Ana", email, hash_password(STRONG), role=role)


# --- Password policy (S2) ---------------------------------------------------


def test_validate_password_rejects_short_password():
    problems = validate_password("short")
    assert any("at least 12" in p for p in problems)


def test_validate_password_rejects_common_password():
    problems = validate_password("Password123!")
    assert any("too common" in p for p in problems)


def test_validate_password_rejects_over_72_bytes():
    problems = validate_password("x" * 80)
    assert any("72 bytes" in p for p in problems)


def test_validate_password_accepts_strong_password():
    assert validate_password(STRONG) == []


# --- Login behaviour (S2) ---------------------------------------------------


def test_authenticate_success_returns_public_user():
    conn = make_conn()
    uid = make_user(conn)
    user = authenticate(conn, "ana@example.com", STRONG)
    assert user["id"] == uid
    assert user["role"] == "student"
    assert "password_hash" not in user


def test_authenticate_unknown_email_uses_generic_error():
    conn = make_conn()
    with pytest.raises(AuthenticationError) as excinfo:
        authenticate(conn, "nobody@example.com", STRONG)
    assert str(excinfo.value) == GENERIC_LOGIN_ERROR


def test_authenticate_wrong_password_uses_generic_error_and_counts():
    conn = make_conn()
    uid = make_user(conn)
    with pytest.raises(AuthenticationError) as excinfo:
        authenticate(conn, "ana@example.com", "wrong-password-xyz")
    assert str(excinfo.value) == GENERIC_LOGIN_ERROR
    row = get_auth_user_by_email(conn, "ana@example.com")
    assert row["id"] == uid
    assert row["failed_login_attempts"] == 1
    assert row["locked_until"] is None


def test_authenticate_locks_account_after_max_failures():
    conn = make_conn()
    make_user(conn)
    for _ in range(5):
        with pytest.raises(AuthenticationError):
            authenticate(conn, "ana@example.com", "wrong-password-xyz")
    row = get_auth_user_by_email(conn, "ana@example.com")
    assert row["failed_login_attempts"] == 5
    assert row["locked_until"] is not None


def test_locked_account_rejects_even_correct_password():
    conn = make_conn()
    make_user(conn)
    for _ in range(5):
        with pytest.raises(AuthenticationError):
            authenticate(conn, "ana@example.com", "wrong-password-xyz")
    with pytest.raises(AuthenticationError) as excinfo:
        authenticate(conn, "ana@example.com", STRONG)
    assert str(excinfo.value) == GENERIC_LOGIN_ERROR


def test_expired_lockout_allows_login_and_resets_counter():
    conn = make_conn()
    uid = make_user(conn)
    conn.execute(
        "UPDATE users SET failed_login_attempts = 5, "
        "locked_until = datetime('now', '-1 minute') WHERE id = ?",
        (uid,),
    )
    conn.commit()
    user = authenticate(conn, "ana@example.com", STRONG)
    assert user["id"] == uid
    row = get_auth_user_by_email(conn, "ana@example.com")
    assert row["failed_login_attempts"] == 0
    assert row["locked_until"] is None


def test_successful_login_resets_failed_attempts():
    conn = make_conn()
    make_user(conn)
    with pytest.raises(AuthenticationError):
        authenticate(conn, "ana@example.com", "wrong-password-xyz")
    authenticate(conn, "ana@example.com", STRONG)
    row = get_auth_user_by_email(conn, "ana@example.com")
    assert row["failed_login_attempts"] == 0


def test_inactive_user_cannot_log_in():
    conn = make_conn()
    uid = make_user(conn)
    conn.execute("UPDATE users SET active = 0 WHERE id = ?", (uid,))
    conn.commit()
    with pytest.raises(AuthenticationError) as excinfo:
        authenticate(conn, "ana@example.com", STRONG)
    assert str(excinfo.value) == GENERIC_LOGIN_ERROR


# --- RBAC as data (S4, guide Section 5.1) -----------------------------------


def test_rbac_catalog_is_seeded_in_schema():
    conn = make_conn()
    roles = {
        r["name"] for r in conn.execute("SELECT name FROM roles").fetchall()
    }
    assert roles == {"student", "helper", "admin", "auditor"}
    permissions = {
        r["name"]
        for r in conn.execute("SELECT name FROM permissions").fetchall()
    }
    assert permissions == set(ALL_PERMISSIONS)
    assert len(permissions) >= 12


def test_student_permissions_match_matrix():
    conn = make_conn()
    uid = make_user(conn)
    perms = get_user_permissions(conn, uid)
    assert "match.request" in perms
    assert "assessment.create" in perms
    assert "user.manage" not in perms
    assert "audit.view" not in perms


def test_role_change_takes_effect_immediately():
    conn = make_conn()
    uid = make_user(conn)
    assert not has_permission(conn, uid, "user.manage")
    set_user_role(conn, uid, "admin")
    assert has_permission(conn, uid, "user.manage")
    assert not has_permission(conn, uid, "audit.view")


def test_auditor_has_audit_view_but_cannot_request_matches():
    conn = make_conn()
    uid = make_user(conn, role="auditor")
    assert has_permission(conn, uid, "audit.view")
    assert has_permission(conn, uid, "match.view_all")
    assert not has_permission(conn, uid, "match.request")


def test_helper_can_create_skills_student_cannot():
    conn = make_conn()
    student = make_user(conn, email="s@example.com", role="student")
    helper = make_user(conn, email="h@example.com", role="helper")
    assert not has_permission(conn, student, "skill.create")
    assert has_permission(conn, helper, "skill.create")


def test_inactive_user_has_no_permissions():
    conn = make_conn()
    uid = make_user(conn, role="admin")
    conn.execute("UPDATE users SET active = 0 WHERE id = ?", (uid,))
    conn.commit()
    assert get_user_permissions(conn, uid) == frozenset()


# --- Migration of pre-RBAC databases ----------------------------------------


def test_old_users_table_is_migrated_in_place(tmp_path):
    db_path = str(tmp_path / "old.db")
    old = sqlite3.connect(db_path)
    old.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            display_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        );
        INSERT INTO users (display_name, email, password_hash)
        VALUES ('Old', 'old@example.com', 'hash');
        """
    )
    old.commit()
    old.close()

    conn = connect(db_path)
    row = conn.execute(
        "SELECT role, failed_login_attempts, locked_until "
        "FROM users WHERE email = 'old@example.com'"
    ).fetchone()
    assert row["role"] == "student"
    assert row["failed_login_attempts"] == 0
    assert row["locked_until"] is None
    role_count = conn.execute("SELECT COUNT(*) AS c FROM roles").fetchone()["c"]
    assert role_count == 4
    conn.close()
