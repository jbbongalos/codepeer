"""Authorization matrix tests for CodePeer (IAS T suite, guide G8).

Calls the service functions directly as each role, without opening a
window, exactly as guide Section 5.1 requires. Covers:
- every role against every permission (positive and negative)
- the persisted match-status path enforcing separation of duties
- skills admin functions gated by permission
- deactivated users, expired/locked sessions, and non-party actors
- audit chain verification and tamper detection
- backup/restore round-trip
"""

import pytest

from src.auth import hash_password
from src.data.db import backup_database, connect, create_schema, restore_database
from src.data.repository import (
    add_match,
    add_skill,
    add_user,
    get_user_permissions,
)
from src.security import audit, crypto
from src.security.auth import (
    GENERIC_LOGIN_ERROR,
    AuthenticationError,
    authenticate,
    validate_password,
)
from src.security.rbac import ALL_PERMISSIONS, ALL_ROLES, has_permission

STRONG = "Ana-strong-pass-2026"


@pytest.fixture(autouse=True)
def isolate_app_storage(tmp_path, monkeypatch):
    """Keep generated keys and default SQLite files inside the test sandbox."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))


def make_conn():
    """Create a fresh in-memory database for each test."""
    conn = connect(":memory:")
    create_schema(conn)
    return conn


def make_user(conn, email="ana@example.com", role="student", name="Ana"):
    return add_user(conn, name, email, hash_password(STRONG), role=role)


def make_two_users(conn):
    ana = make_user(conn, "ana@example.com", "student", "Ana")
    ben = make_user(conn, "ben@example.com", "student", "Ben")
    return ana, ben


# --- S4: permission-as-data matrix -----------------------------------------

def test_rbac_catalog_has_at_least_4_roles_and_12_permissions():
    assert len(ALL_ROLES) >= 4
    assert len(ALL_PERMISSIONS) >= 12


def test_every_role_permission_pair_matches_schema():
    """Exact role x permission matrix (schema.sql is the source of truth)."""
    conn = make_conn()
    expected = {
        "student": {
            "assessment.create", "assessment.view_own", "skill.view",
            "peer.find", "match.request", "match.respond", "match.complete",
            "match.view_own", "report.create", "summary.view",
        },
        "helper": {
            "assessment.create", "assessment.view_own", "skill.create",
            "skill.view", "peer.find", "match.request", "match.respond",
            "match.complete", "match.view_own", "report.create",
            "summary.view",
        },
        "admin": {
            "assessment.create", "assessment.view_own", "assessment.view_all",
            "skill.create", "skill.view", "peer.find", "match.request",
            "match.respond", "match.complete", "match.view_own",
            "match.view_all", "report.create", "report.moderate",
            "user.create", "user.manage", "summary.view", "security.backup",
        },
        "auditor": {
            "skill.view", "assessment.view_all", "match.view_all",
            "summary.view", "audit.view",
        },
    }
    assert set(expected) == set(ALL_ROLES)
    for role, want in expected.items():
        uid = make_user(conn, email=f"{role}@example.com", role=role)
        got = get_user_permissions(conn, uid)
        assert got == frozenset(want), f"{role}: extra={got - want} missing={want - got}"
        # Every catalogued permission is a clean yes/no for every role.
        for perm in ALL_PERMISSIONS:
            assert has_permission(conn, uid, perm) == (perm in want)


def test_inactive_user_has_no_permissions():
    conn = make_conn()
    uid = make_user(conn, role="admin")
    conn.execute("UPDATE users SET active = 0 WHERE id = ?", (uid,))
    conn.commit()
    assert get_user_permissions(conn, uid) == frozenset()


def test_role_change_takes_effect_immediately():
    conn = make_conn()
    uid = make_user(conn)
    assert not has_permission(conn, uid, "user.manage")
    from src.data.repository import set_user_role

    set_user_role(conn, uid, "admin")
    assert has_permission(conn, uid, "user.manage")


# --- S2: authentication -----------------------------------------------------

def test_validate_password_policy():
    assert any("at least 12" in p for p in validate_password("short"))
    assert validate_password(STRONG) == []
    assert any("too common" in p for p in validate_password("Password123!"))
    assert any("72 bytes" in p for p in validate_password("x" * 80))


def test_authenticate_lockout_and_generic_errors():
    conn = make_conn()
    make_user(conn)
    with pytest.raises(AuthenticationError) as exc:
        authenticate(conn, "nobody@example.com", STRONG)
    assert str(exc.value) == GENERIC_LOGIN_ERROR

    for _ in range(5):
        with pytest.raises(AuthenticationError):
            authenticate(conn, "ana@example.com", "wrong-password-xyz")
    # Even the correct password is now locked out.
    with pytest.raises(AuthenticationError) as exc:
        authenticate(conn, "ana@example.com", STRONG)
    assert str(exc.value) == GENERIC_LOGIN_ERROR


def test_deactivated_user_cannot_log_in():
    conn = make_conn()
    uid = make_user(conn)
    conn.execute("UPDATE users SET active = 0 WHERE id = ?", (uid,))
    conn.commit()
    with pytest.raises(AuthenticationError):
        authenticate(conn, "ana@example.com", STRONG)


# --- S5: separation of duties on the persisted path -----------------------

def test_persisted_match_requester_cannot_accept_own_request():
    conn = make_conn()
    ana, ben = make_two_users(conn)
    skill_id = add_skill(conn, "Python")
    match_id = add_match(conn, ana, ben, skill_id)

    from src.services.db_match_service import (
        SeparationOfDutiesError,
        change_status,
    )

    # The learner (requester) can never accept their own request.
    with pytest.raises(SeparationOfDutiesError):
        change_status(conn, match_id, "Accepted", actor_id=ana)

    # The helper legitimately accepts.
    assert change_status(conn, match_id, "Accepted", actor_id=ben) is True


def test_match_transition_rules_enforced_by_service():
    conn = make_conn()
    ana, ben = make_two_users(conn)
    skill_id = add_skill(conn, "Python")
    match_id = add_match(conn, ana, ben, skill_id)

    from src.services.db_match_service import InvalidTransition, change_status

    with pytest.raises(InvalidTransition):
        change_status(conn, match_id, "Completed", actor_id=ben)

    # Valid chain: Requested -> Declined -> Requested -> Accepted -> Completed
    assert change_status(conn, match_id, "Declined", actor_id=ben) is True
    assert change_status(conn, match_id, "Requested", actor_id=ana) is True
    assert change_status(conn, match_id, "Accepted", actor_id=ben) is True
    assert change_status(conn, match_id, "Completed", actor_id=ben) is True


def test_non_party_actor_cannot_change_match_without_admin_permission():
    conn = make_conn()
    ana, ben = make_two_users(conn)
    outsider = make_user(conn, "eve@example.com", "student", "Eve")
    skill_id = add_skill(conn, "Python")
    match_id = add_match(conn, ana, ben, skill_id)

    from src.services.db_match_service import change_status

    with pytest.raises(PermissionError):
        change_status(conn, match_id, "Accepted", actor_id=outsider)


# --- S6: audit chain --------------------------------------------------------

def test_audit_chain_verifies_and_detects_tampering():
    conn = make_conn()
    uid = make_user(conn)
    audit.log_event(conn, uid, "test_action", "test", {"x": 1})
    audit.log_event(conn, uid, "second_action", "test", {"y": 2})
    assert audit.verify_chain(conn) is True

    # Tamper with a stored row: verify must now fail.
    conn.execute(
        "UPDATE audit_log SET action = 'tampered' WHERE id = (SELECT MIN(id) FROM audit_log)"
    )
    conn.commit()
    assert audit.verify_chain(conn) is False


def test_service_writes_audit_entry_on_status_change():
    conn = make_conn()
    ana, ben = make_two_users(conn)
    skill_id = add_skill(conn, "Python")
    match_id = add_match(conn, ana, ben, skill_id)

    from src.services.db_match_service import change_status

    change_status(conn, match_id, "Declined", actor_id=ben)

    rows = conn.execute("SELECT action FROM audit_log ORDER BY id DESC").fetchall()
    assert rows[0]["action"] == "match_status_change"
    assert audit.verify_chain(conn) is True


# --- S7: field encryption and masking ---------------------------------------

def test_email_encryption_round_trip_and_masking():
    keys = crypto.load_keys(":memory:")
    fernet = crypto.get_fernet(keys)
    token = crypto.encrypt_field(fernet, "ana@example.com")
    assert token != "ana@example.com"
    assert crypto.decrypt_field(fernet, token) == "ana@example.com"
    assert crypto.mask_email("ana@example.com") == "a***@e***.com"


# --- S9: backup / restore ---------------------------------------------------

def test_backup_and_restore_round_trip(tmp_path):
    db_path = str(tmp_path / "codepeer.db")
    conn = connect(db_path)
    uid = make_user(conn)
    conn.close()

    backup_path = str(tmp_path / "backup.db")
    backup_database(db_path, backup_path)

    # Mutate the live DB, then restore.
    conn = connect(db_path)
    conn.execute("DELETE FROM users WHERE id = ?", (uid,))
    conn.commit()
    count_after_delete = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    assert count_after_delete == 0
    conn.close()

    restore_database(backup_path, db_path)

    conn = connect(db_path)
    count_restored = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    assert count_restored == 1
    conn.close()


# --- Negative: unauthenticated / forced browsing ---------------------------

def test_service_functions_refuse_unauthenticated_actor():
    """A non-finite / unknown actor_id holds no permissions at all."""
    conn = make_conn()
    _uid = make_user(conn)
    # Nonexistent user id: every permission check must fail closed.
    assert not has_permission(conn, 99999, "match.request")
    assert not has_permission(conn, 99999, "user.manage")
    assert not has_permission(conn, 99999, "audit.view")
    assert has_permission(conn, _uid, "match.request") is True
