"""Gate tests for admin_service / auth_service.

These call the service functions directly as each role, without a window.
They also cover the DENY audit entries written by require_permission.
"""

import pytest

from src.auth import hash_password
from src.data.db import connect, create_schema
from src.data.repository import add_user, get_user_by_id
from src.security import audit, crypto
from src.security.auth import get_session_user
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
    with pytest.raises(PermissionDeniedError):
        assign_role(conn, student, student, "admin")
    assert assign_role(conn, admin, target, "helper") is True
    assert get_user_by_id(conn, target)["role"] == "helper"

    with pytest.raises(PermissionDeniedError):
        set_user_active(conn, student, target, False)
    assert set_user_active(conn, admin, target, False) is True
    assert get_user_by_id(conn, target)["active"] == 0
    assert set_user_active(conn, admin, target, True) is True
    assert audit.verify_chain(conn)


def test_last_active_admin_cannot_be_demoted_or_deactivated():
    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")

    with pytest.raises(ValueError, match="last active administrator"):
        assign_role(conn, admin, admin, "student")
    with pytest.raises(ValueError, match="own account"):
        set_user_active(conn, admin, admin, False)

    assert get_user_by_id(conn, admin)["role"] == "admin"
    assert get_user_by_id(conn, admin)["active"] == 1
    assert any(
        event["action"] == "admin_guard_denied"
        for event in audit.list_events(conn)
    )
    assert audit.verify_chain(conn)


def test_admin_may_remove_an_admin_only_when_another_active_admin_remains():
    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")
    second_admin = make_user(conn, "second@example.com", "admin")
    student = make_user(conn, "student@example.com", "student")

    assert assign_role(conn, admin, second_admin, "helper") is True
    assert set_user_active(conn, admin, second_admin, False) is True

    with pytest.raises(ValueError, match="own account"):
        set_user_active(conn, admin, admin, False)
    with pytest.raises(ValueError, match="last active administrator"):
        assign_role(conn, admin, admin, "student")

    assert get_user_by_id(conn, admin)["role"] == "admin"
    assert get_user_by_id(conn, admin)["active"] == 1
    assert get_user_by_id(conn, student)["role"] == "student"


# --- admin_service: skills / assessments / reports -------------------------


def test_last_admin_cannot_be_demoted_or_deactivated():
    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")
    with pytest.raises(ValueError):
        assign_role(conn, admin, admin, "student")
    with pytest.raises(ValueError):
        set_user_active(conn, admin, admin, False)
    # With a second active admin, demotion is allowed again.
    second = make_user(conn, "admin2@example.com", "admin")
    assert assign_role(conn, second, admin, "student") is True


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


def test_signup_always_student_and_first_admin_is_explicit():
    from src.services.auth_service import create_first_admin

    conn = make_conn()
    # Regular sign-up never grants admin, even on an empty database.
    first = register_account(conn, "First", "first@example.com", STRONG)
    assert first["role"] == "student"
    # Once any account exists, first-admin creation refuses to run.
    with pytest.raises(RegistrationError):
        create_first_admin(conn, "Boss", "boss@example.com", STRONG)


def test_create_first_admin_only_on_empty_database():
    from src.services.auth_service import create_first_admin

    conn = make_conn()
    admin = create_first_admin(conn, "Boss", "boss@example.com", STRONG)
    assert admin["role"] == "admin"
    with pytest.raises(RegistrationError):
        create_first_admin(conn, "Second", "second@example.com", STRONG)
    # The created admin can sign in immediately.
    assert login_user(conn, "boss@example.com", STRONG)["role"] == "admin"
    keys = crypto.load_keys()
    row = get_user_by_id(conn, admin["id"])
    assert crypto.decrypt_field(crypto.get_fernet(keys), row["email_encrypted"]) == (
        "boss@example.com"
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
    # Fixture user was inserted via repository directly (no encrypted
    # copy), so the masked value comes from its redacted placeholder.
    assert masked[student] == "u***@r***.invalid"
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
    fails closed instead of inventing a new key."""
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


def test_session_token_stored_only_as_digest():
    from src.security.auth import hash_session_token

    conn = make_conn()
    register_account(conn, "First", "first@example.com", STRONG)
    user = login_user(conn, "first@example.com", STRONG)
    row = get_user_by_id(conn, user["id"])
    assert row["session_token"] == hash_session_token(user["session_token"])
    assert row["session_token"] != user["session_token"]


def test_email_stored_blind_indexed_not_plaintext():
    conn = make_conn()
    created = register_account(conn, "First", "first@example.com", STRONG)
    row = conn.execute(
        "SELECT email, email_hmac FROM users WHERE id = ?", (created["id"],)
    ).fetchone()
    assert "first@example.com" not in row["email"]
    assert row["email"].endswith("@redacted.invalid")
    assert row["email_hmac"]
    # Login by plaintext email still works and returns the real address.
    logged = login_user(conn, "first@example.com", STRONG)
    assert logged["email"] == "first@example.com"


def test_read_service_sanitizes_and_denies():
    from src.security.rbac import PermissionDeniedError as PDE
    from src.services.read_service import (
        list_assessments_for_actor,
        list_reports_for_moderator,
        list_users_for_actor,
    )

    conn = make_conn()
    admin = make_user(conn, "admin@example.com", "admin")
    student = make_user(conn, "stu@example.com", "student")
    users = list_users_for_actor(conn, student)
    assert users and all("session_token" not in u for u in users)
    assert all("password_hash" not in u for u in users)
    with pytest.raises(PDE):
        list_users_for_actor(conn, None)
    with pytest.raises(PDE):
        list_assessments_for_actor(conn, student, admin)
    with pytest.raises(PDE):
        list_reports_for_moderator(conn, student)


def test_backup_file_is_encrypted_at_rest(tmp_path):
    from src.services.admin_service import create_backup

    db_file = str(tmp_path / "live.db")
    conn = connect(db_file)
    create_schema(conn)
    admin = make_user(conn, "admin@example.com", "admin")
    backup = create_backup(conn, admin, db_file)
    raw = backup.read_bytes()
    assert not raw.startswith(b"SQLite format 3")
    conn.close()


def test_theme_preference_roundtrip():
    from src.services.auth_service import (
        get_theme_preference,
        set_theme_preference,
    )

    conn = make_conn()
    user = make_user(conn, "stu@example.com", "student")
    assert get_theme_preference(conn, user) == "light"  # default
    assert set_theme_preference(conn, user, "dark") == "dark"
    assert get_theme_preference(conn, user) == "dark"
    assert set_theme_preference(conn, user, "light") == "light"
    with pytest.raises(ValueError):
        set_theme_preference(conn, user, "solarized")
    with pytest.raises(PermissionError):
        set_theme_preference(conn, None, "dark")


def test_design_system_set_theme_switches_role_colors():
    import flet as ft

    from src.utils import design_system as ds

    try:
        ds.set_theme(True)
        assert ds.CARD == ds._DARK_THEME["CARD"]
        assert ds.TEXT_PRIMARY == ds._DARK_THEME["TEXT_PRIMARY"]
        card = ds.card(ft.Text("x"))
        assert card.bgcolor == ds._DARK_THEME["CARD"]
        title = ds.text_title_large("Hi")
        assert title.color == ds._DARK_THEME["TEXT_PRIMARY"]
        # Dropdown fill/text follow the theme (no white-on-white text).
        dropdown = ds.create_dropdown(label="Skill", hint_text="Select")
        assert dropdown.fill_color == ds._DARK_THEME["CARD"]
        assert dropdown.color == ds._DARK_THEME["TEXT_PRIMARY"]
    finally:
        ds.set_theme(False)
    assert ds.CARD == ds._LIGHT_THEME["CARD"]


def test_login_then_logout_revokes_session():
    conn = make_conn()
    register_account(conn, "First", "first@example.com", STRONG)
    user = login_user(conn, "first@example.com", STRONG)
    assert user["session_token"]
    assert logout_user(conn, user["id"], user["session_token"]) is True
    # Second logout with the revoked token fails closed.
    assert logout_user(conn, user["id"], user["session_token"]) is False


def test_session_rejects_tampered_and_expired_tokens():
    conn = make_conn()
    created = register_account(conn, "Session User", "session@example.com", STRONG)
    user = login_user(conn, "session@example.com", STRONG)

    assert get_session_user(conn, created["id"], user["session_token"])
    assert get_session_user(conn, created["id"], user["session_token"] + "x") is None

    conn.execute(
        "UPDATE users SET session_expires = datetime('now', '-1 hour') WHERE id = ?",
        (created["id"],),
    )
    conn.commit()
    assert get_session_user(conn, created["id"], user["session_token"]) is None
    assert audit.verify_chain(conn)
