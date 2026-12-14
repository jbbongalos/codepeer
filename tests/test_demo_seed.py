"""Tests for the demo dataset seeder."""

from src.auth import verify_password
from src.data.db import connect
from src.data.demo_seed import (
    ADMIN_USER,
    AUDITOR_USER,
    DEMO_USERS,
    reset_demo,
    seed_admin,
    seed_auditor,
    seed_demo,
    seed_if_empty,
)
from src.data.repository import (
    add_user,
    get_auth_user_by_email,
    get_user_by_email,
    list_assessments,
    list_matches,
)

DEMO_TEST_PASSWORD = "Demo-seed-password-2026!"
REPAIR_PASSWORD = "Repair-password-2026!"


def _db(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    return str(tmp_path / "codepeer.db")


def test_seed_creates_users_scores_and_matches(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)

    summary = seed_demo(password=DEMO_TEST_PASSWORD)
    assert summary["users_created"] == len(DEMO_USERS)
    assert summary["assessments_created"] == 16
    assert summary["matches_created"] == 4

    conn = connect()
    alice = get_user_by_email(conn, "demo.alice@codepeer.dev")
    assert alice is not None
    assert alice["display_name"] == "Alice Rivera"

    scores = {
        a["skill_name"]: a["score"]
        for a in list_assessments(conn, alice["id"])
    }
    assert scores == {
        "Python": 45,
        "SQL": 88,
        "Git": 92,
        "JavaScript": 38,
    }

    matches = list_matches(conn, alice["id"])
    by_skill = {m["skill_name"]: m["status"] for m in matches}
    assert by_skill == {
        "Python": "Requested",
        "SQL": "Accepted",
        "Git": "Completed",
        "JavaScript": "Declined",
    }
    conn.close()


def test_seed_is_idempotent_and_password_verifies(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    seed_demo(password=DEMO_TEST_PASSWORD)

    second = seed_demo(password=DEMO_TEST_PASSWORD)
    assert second == {
        "users_created": 0,
        "assessments_created": 0,
        "matches_created": 0,
    }

    conn = connect()
    bob = get_user_by_email(conn, "demo.bob@codepeer.dev")
    conn.close()
    assert bob is not None


def test_seed_demo_requires_explicit_password(tmp_path, monkeypatch):
    """No default demo password exists in source."""
    _db(tmp_path, monkeypatch)
    import pytest

    with pytest.raises(ValueError):
        seed_demo()
    with pytest.raises(ValueError):
        seed_if_empty()


def test_demo_password_actually_signs_in(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    seed_demo(password=DEMO_TEST_PASSWORD)

    from src.data.db import connect as connect2

    conn = connect2()
    row = get_auth_user_by_email(conn, "demo.alice@codepeer.dev")
    conn.close()
    assert verify_password(DEMO_TEST_PASSWORD, row["password_hash"])


def test_seed_if_empty_creates_default_accounts(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)

    assert seed_if_empty(password=REPAIR_PASSWORD) is True
    assert seed_if_empty(password=REPAIR_PASSWORD) is False

    conn = connect()
    alice = get_auth_user_by_email(conn, "demo.alice@codepeer.dev")
    conn.close()
    assert alice is not None
    assert verify_password(REPAIR_PASSWORD, alice["password_hash"])


def test_seed_if_empty_repairs_existing_demo_credentials(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    seed_demo(password=DEMO_TEST_PASSWORD)
    conn = connect()
    conn.execute("DROP TABLE demo_seed_state")
    conn.commit()
    conn.close()

    assert seed_if_empty(password=REPAIR_PASSWORD) is True

    conn = connect()
    alice = get_auth_user_by_email(conn, "demo.alice@codepeer.dev")
    conn.close()
    assert alice is not None
    assert verify_password(REPAIR_PASSWORD, alice["password_hash"])
    assert not verify_password(DEMO_TEST_PASSWORD, alice["password_hash"])


def test_seed_if_empty_preserves_custom_demo_password(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    seed_demo(password=DEMO_TEST_PASSWORD)

    assert seed_if_empty() is False

    conn = connect()
    alice = get_auth_user_by_email(conn, "demo.alice@codepeer.dev")
    conn.close()
    assert alice is not None
    assert verify_password(DEMO_TEST_PASSWORD, alice["password_hash"])


def test_seed_if_empty_skips_databases_with_real_users(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    conn = connect()
    add_user(conn, "Real Person", "real@example.com", "hash")
    conn.close()

    assert seed_if_empty() is False

    conn = connect()
    assert get_user_by_email(conn, "demo.alice@codepeer.dev") is None
    conn.close()


def test_seed_admin_creates_loginable_admin(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    result = seed_admin(password=DEMO_TEST_PASSWORD)
    assert result == {"admin_email": ADMIN_USER[1], "created": True}

    conn = connect()
    admin = get_auth_user_by_email(conn, ADMIN_USER[1])
    conn.close()
    assert admin is not None
    assert admin["role"] == "admin"
    assert verify_password(DEMO_TEST_PASSWORD, admin["password_hash"])

    # Running again updates the password instead of duplicating.
    assert seed_admin(password=REPAIR_PASSWORD)["created"] is False
    conn = connect()
    admin = get_auth_user_by_email(conn, ADMIN_USER[1])
    conn.close()
    assert verify_password(REPAIR_PASSWORD, admin["password_hash"])


def test_seed_auditor_creates_loginable_auditor(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    result = seed_auditor(password=DEMO_TEST_PASSWORD)
    assert result == {"auditor_email": AUDITOR_USER[1], "created": True}
    conn = connect()
    auditor = get_auth_user_by_email(conn, AUDITOR_USER[1])
    conn.close()
    assert auditor is not None
    assert auditor["role"] == "auditor"
    assert verify_password(DEMO_TEST_PASSWORD, auditor["password_hash"])


def test_reset_removes_only_demo_users(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    seed_demo(password=DEMO_TEST_PASSWORD)

    conn = connect()
    keep_id = add_user(conn, "Real Person", "real@example.com", "hash")
    conn.close()

    removed = reset_demo()
    assert removed["users"] == len(DEMO_USERS)
    assert removed["assessments"] == 16
    assert removed["matches"] == 4

    conn = connect()
    assert get_user_by_email(conn, "demo.alice@codepeer.dev") is None
    assert get_user_by_email(conn, "real@example.com") is not None
    assert get_user_by_email(conn, "real@example.com")["id"] == keep_id
    conn.close()
