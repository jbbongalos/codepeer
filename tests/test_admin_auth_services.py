"""Gate tests for admin_service / auth_service (IAS G-items).

These call the service functions directly as each role, without a window,
exactly as combined guide Section 5.1 requires. They also cover the
DENY audit entries written by require_permission.
"""

import pytest

from src.auth import hash_password
from src.data.db import connect, create_schema
from src.data.repository import add_user, get_user_by_id
from src.security import audit, crypto
from src.security.rbac import PermissionDeniedError
from src.services.admin_service import (
    add_skill,
    assign_role,
    create_assessment,
    create_user,
    moderate_report,
    report_user,
    set_user_active,
)
from src.services.auth_service import (
    RegistrationError,
    login_user,
    logout_user,
    register_account,
)

STRONG = "Ana-strong-pass-2026"


@pytest.fixture(autouse=True)
def isolate_app_storage(tmp_path, monkeypatch):
    """Keep generated keys and default SQLite files inside the sandbox."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))


def make_conn():
    """Create a fresh in-memory database."""
    conn = connect(":memory:")
    create_schema(conn)
    return conn


def make_user(conn, email, role):
    """Create a user with the shared strong password."""
    return add_user(conn, email.split("@")[0], email, hash_password(STRONG), role=role)


# --- admin_service: user.create -------------------------------------------


def test_create_user_denied_for_student_and_audited():
    conn = make_conn()
    student = make_user(conn, "stu@example.com", "student")
    with pytest.raises(PermissionDeniedError):
        create_user(conn, student, "New", "new@example.com", STRONG)
    actions = [e["action"] for e in audit.list_events(conn)]
    assert "permission_denied" in actions
    assert audit.verify_chain(conn)


def test_create_user_by_admin_stores_encrypted_email():
    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")
    uid = create_user(
        conn, admin, "New User", "new@example.com", STRONG, role="helper"
    )
    row = get_user_by_id(conn, uid)
    assert row["role"] == "helper"
    keys = crypto.load_keys()
    decrypted = crypto.decrypt_field(crypto.get_fernet(keys), row["email_encrypted"])
    assert decrypted == "new@example.com"
    assert audit.verify_chain(conn)


def test_create_user_rejects_weak_password_and_bad_role():
    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")
    with pytest.raises(ValueError):
        create_user(conn, admin, "New", "new@example.com", "password123")
    with pytest.raises(ValueError):
        create_user(conn, admin, "New", "new@example.com", STRONG, role="root")


# --- admin_service: user.manage -------------------------------------------


def test_assign_role_and_set_active_gated_by_user_manage():
    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")
    student = make_user(conn, "stu@example.com", "student")
    target = make_user(conn, "target@example.com", "student")

    with pytest.raises(PermissionDeniedError):
        assign_role(conn, student, target, "helper")
    assert assign_role(conn, admin, target, "helper") is True
    assert get_user_by_id(conn, target)["role"] == "helper"

    with pytest.raises(PermissionDeniedError):
        set_user_active(conn, student, target, False)
    assert set_user_active(conn, admin, target, False) is True
    assert get_user_by_id(conn, target)["active"] == 0
    assert set_user_active(conn, admin, target, True) is True
    assert audit.verify_chain(conn)


# --- admin_service: skills / assessments / reports -------------------------


def test_add_skill_requires_skill_create():
    conn = make_conn()
    helper = make_user(conn, "help@example.com", "helper")
    student = make_user(conn, "stu@example.com", "student")
    with pytest.raises(PermissionDeniedError):
        add_skill(conn, student, "Rust")
    skill_id = add_skill(conn, helper, "Rust")
    assert skill_id >= 1


def test_create_assessment_only_own_account():
    conn = make_conn()
    ana = make_user(conn, "ana@example.com", "student")
    ben = make_user(conn, "ben@example.com", "student")
    skill_id = add_skill(conn, make_user(conn, "h@example.com", "helper"), "Python")
    with pytest.raises(PermissionError):
        create_assessment(conn, ana, ben, skill_id, 90)
    assert create_assessment(conn, ana, ana, skill_id, 90) >= 1
    with pytest.raises(ValueError):
        create_assessment(conn, ana, ana, skill_id, 101)


def test_report_and_moderate_flow():
    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")
    ana = make_user(conn, "ana@example.com", "student")
    ben = make_user(conn, "ben@example.com", "student")
    with pytest.raises(ValueError):
        report_user(conn, ana, ana, "self report")
    report_id = report_user(conn, ana, ben, "spam")
    with pytest.raises(PermissionDeniedError):
        moderate_report(conn, ana, report_id)
    assert moderate_report(conn, admin, report_id) is True
    assert audit.verify_chain(conn)


# --- auth_service: registration bootstrap + session lifecycle --------------


def test_first_registered_user_is_admin_later_users_student():
    conn = make_conn()
    first = register_account(conn, "First", "first@example.com", STRONG)
    second = register_account(conn, "Second", "second@example.com", STRONG)
    assert first["role"] == "admin"
    assert second["role"] == "student"
    keys = crypto.load_keys()
    row = get_user_by_id(conn, second["id"])
    assert crypto.decrypt_field(crypto.get_fernet(keys), row["email_encrypted"]) == (
        "second@example.com"
    )


def test_register_rejects_duplicate_and_weak_password():
    conn = make_conn()
    register_account(conn, "First", "first@example.com", STRONG)
    with pytest.raises(RegistrationError):
        register_account(conn, "Again", "first@example.com", STRONG)
    with pytest.raises(RegistrationError):
        register_account(conn, "Weak", "weak@example.com", "password123")


def test_reset_password_and_masked_user_list():
    from src.services.admin_service import list_users_for_admin, reset_password

    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")
    student = make_user(conn, "stu@example.com", "student")
    with pytest.raises(PermissionDeniedError):
        reset_password(conn, student, student, "New-strong-pass-2026")
    with pytest.raises(ValueError):
        reset_password(conn, admin, student, "password123")
    assert reset_password(conn, admin, student, "New-strong-pass-2026") is True
    # Login with the reset password works through the auth service.
    assert login_user(conn, "stu@example.com", "New-strong-pass-2026")["id"] == student
    users = list_users_for_admin(conn, admin)
    masked = {u["id"]: u["email"] for u in users}
    assert masked[student].startswith("s***@")
    assert "email_encrypted" not in users[0]
    with pytest.raises(PermissionDeniedError):
        list_users_for_admin(conn, student)


def test_audit_view_gate_and_backup_restore(tmp_path):
    from src.services.admin_service import (
        create_backup,
        list_audit_events,
        restore_backup,
        verify_audit_chain,
    )

    db_file = str(tmp_path / "live.db")
    conn = connect(db_file)
    create_schema(conn)
    admin = make_user(conn, "admin@example.com", "admin")
    auditor = make_user(conn, "auditor@example.com", "auditor")
    student = make_user(conn, "stu@example.com", "student")

    with pytest.raises(PermissionDeniedError):
        list_audit_events(conn, admin)  # auditor independence: no audit.view
    assert verify_audit_chain(conn, auditor) is True
    with pytest.raises(PermissionDeniedError):
        create_backup(conn, student, db_file)

    backup = create_backup(conn, admin, db_file)
    assert backup.exists()
    conn.execute("UPDATE users SET role = 'helper' WHERE id = ?", (student,))
    conn.commit()
    assert get_user_by_id(conn, student)["role"] == "helper"
    assert restore_backup(conn, admin, str(backup), db_file) is True
    conn.close()
    conn = connect(db_file)
    assert get_user_by_id(conn, student)["role"] == "student"


def test_match_read_helpers_enforce_party_or_view_all():
    from src.data.repository import add_match, add_skill
    from src.services.db_match_service import (
        get_match_counts,
        get_match_for_actor,
        list_matches_for_actor,
    )

    conn = make_conn()
    learner = make_user(conn, "learner@example.com", "student")
    helper = make_user(conn, "helper@example.com", "helper")
    outsider = make_user(conn, "outsider@example.com", "student")
    admin = make_user(conn, "admin@example.com", "admin")
    skill_id = add_skill(conn, "Python")
    match_id = add_match(conn, learner, helper, skill_id)

    assert [m["id"] for m in list_matches_for_actor(conn, helper, helper)] == [match_id]
    assert get_match_for_actor(conn, learner, match_id)["id"] == match_id
    # Admin holds match.view_all; auditor-style outsiders do not.
    assert get_match_for_actor(conn, admin, match_id)["id"] == match_id
    with pytest.raises(PermissionError):
        get_match_for_actor(conn, outsider, match_id)
    with pytest.raises(PermissionError):
        list_matches_for_actor(conn, outsider, learner)
    counts = get_match_counts(conn, learner, learner)
    assert counts["Requested"] == 1
    with pytest.raises(PermissionError):
        get_match_counts(conn, outsider, learner)


def test_crypto_generates_keys_for_empty_db_but_not_over_data(tmp_path):
    """First run over a schema-only DB generates keys; over real data it
    fails closed instead of inventing a new key (guide Section 5.2)."""
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    empty_db = str(tmp_path / "a" / "empty.db")
    conn = connect(empty_db)
    create_schema(conn)
    conn.close()
    keys = crypto.load_keys(empty_db)
    assert keys["field_key"] and keys["audit_key"]

    # Legacy pre-encryption DB: plaintext users, nothing encrypted, no
    # audit rows -> generating keys orphans nothing, so it is first run.
    legacy_db = str(tmp_path / "b" / "legacy.db")
    conn = connect(legacy_db)
    create_schema(conn)
    legacy_id = add_user(conn, "Legacy", "legacy@example.com", hash_password(STRONG))
    conn.close()
    assert crypto.load_keys(legacy_db)["field_key"]
    assert legacy_id >= 1

    # DB with an actually-encrypted field -> missing key fails closed.
    data_db = str(tmp_path / "c" / "data.db")
    (tmp_path / "c").mkdir()
    conn = connect(data_db)
    create_schema(conn)
    add_user(
        conn, "Real", "real@example.com", hash_password(STRONG),
        email_encrypted="gAAAAABfake-encrypted-value",
    )
    conn.close()
    with pytest.raises(crypto.CryptoKeyError):
        crypto.load_keys(data_db)


def test_register_on_legacy_plaintext_db_generates_keys():
    """Regression: signing up on a pre-encryption DB (users exist, but no
    encrypted fields/audit rows/key file) must not fail with
    'Unable to initialize account protection' — keys generate safely."""
    conn = connect()  # default DB in the isolated FLET_APP_STORAGE_DATA
    create_schema(conn)
    add_user(conn, "Legacy", "legacy@example.com", hash_password(STRONG))
    conn.close()

    conn = connect()
    # count_users() > 0, so this registers as a student, not admin.
    user = register_account(conn, "Jakee", "jakee@example.com", STRONG)
    assert user["role"] == "student"
    row = get_user_by_id(conn, user["id"])
    keys = crypto.load_keys()
    assert crypto.decrypt_field(crypto.get_fernet(keys), row["email_encrypted"]) == (
        "jakee@example.com"
    )
    assert audit.verify_chain(conn)


def test_login_then_logout_revokes_session():
    conn = make_conn()
    register_account(conn, "First", "first@example.com", STRONG)
    user = login_user(conn, "first@example.com", STRONG)
    assert user["session_token"]
    assert logout_user(conn, user["id"], user["session_token"]) is True
    # Second logout with the revoked token fails closed.
    assert logout_user(conn, user["id"], user["session_token"]) is False
    assert audit.verify_chain(conn)
