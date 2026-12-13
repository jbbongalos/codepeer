"""Regression tests for repository update and failure paths."""

import sqlite3

import pytest

from src.auth import hash_password
from src.data import repository
from src.data.db import connect, create_schema


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    db = connect(":memory:")
    create_schema(db)
    yield db
    db.close()


def add_user(conn, email="ana@example.com", role="student"):
    return repository.add_user(conn, email.split("@")[0], email, hash_password("Safe-passphrase-2026"), role=role)


def test_update_user_updates_fields_and_returns_false_without_fields(conn):
    user_id = add_user(conn)
    assert repository.update_user(
        conn, user_id, display_name="Ana Updated", email="new@example.com",
        email_encrypted="encrypted", role="helper", active=0,
    )
    user = repository.get_user_by_id(conn, user_id)
    assert user["display_name"] == "Ana Updated"
    assert user["role"] == "helper"
    assert user["active"] == 0
    assert repository.update_user(conn, user_id) is False
    assert repository.update_user(conn, user_id + 999, display_name="Missing") is False


def test_preferences_use_defaults_then_save_theme(conn):
    user_id = add_user(conn)
    assert repository.get_user_preferences(conn, user_id) == {
        "theme": "light", "compact_layout": 0,
    }
    assert repository.set_user_theme(conn, user_id, "dark")
    assert repository.get_user_preferences(conn, user_id)["theme"] == "dark"


def test_account_updates_return_false_for_missing_user_and_revoke_session(conn):
    user_id = add_user(conn)
    conn.execute(
        "UPDATE users SET session_token = 'token', session_expires = 'later' WHERE id = ?",
        (user_id,),
    )
    conn.commit()
    assert repository.set_user_active(conn, user_id, False)
    row = repository.get_user_by_id(conn, user_id)
    assert row["active"] == 0
    assert row["session_token"] is None
    assert repository.set_user_password(conn, user_id, hash_password("New-safe-pass-2026"))
    assert repository.set_user_role(conn, user_id, "helper")
    assert repository.deactivate_user(conn, user_id)
    assert repository.activate_user(conn, user_id)
    assert repository.set_user_active(conn, user_id + 999, True) is False
    assert repository.set_user_password(conn, user_id + 999, "hash") is False
    assert repository.set_user_role(conn, user_id + 999, "student") is False


def test_email_blind_index_backfill_success_and_failure(conn, monkeypatch):
    user_id = add_user(conn)
    monkeypatch.setattr(repository, "email_blind_index", lambda _email: "abc123")
    assert repository.set_email_blind_index(conn, user_id, "ana@example.com")
    row = repository.get_user_by_id(conn, user_id)
    assert row["email_hmac"] == "abc123"
    assert row["email"].endswith("@redacted.invalid")
    assert repository.set_email_blind_index(conn, user_id + 999, "x@example.com") is False
    monkeypatch.setattr(repository, "email_blind_index", lambda _email: None)
    assert repository.set_email_blind_index(conn, user_id, "ana@example.com") is False


def test_auth_lookup_falls_back_to_legacy_plaintext(conn):
    user_id = add_user(conn)
    conn.execute(
        "UPDATE users SET email = ?, email_hmac = NULL WHERE id = ?",
        ("legacy@example.com", user_id),
    )
    conn.commit()
    assert repository.get_auth_user_by_email(conn, "legacy@example.com")["id"] == user_id
    assert repository.get_auth_user_by_email(conn, "missing@example.com") is None


def test_assessment_insert_rejects_missing_foreign_keys(conn):
    with pytest.raises(sqlite3.IntegrityError):
        repository.save_assessment(conn, 999, 999, 50)


def test_report_list_and_resolve_only_once(conn):
    reporter = add_user(conn)
    reported = add_user(conn, "ben@example.com")
    report_id = repository.add_report(conn, reporter, reported, "spam")
    rows = repository.list_reports(conn)
    assert rows[0]["id"] == report_id
    assert rows[0]["reporter_name"] == "ana"
    assert repository.resolve_report(conn, report_id)
    assert repository.resolve_report(conn, report_id) is False
    assert repository.resolve_report(conn, report_id + 999) is False


def test_checked_match_status_and_skill_deletion_edges(conn):
    learner = add_user(conn)
    helper = add_user(conn, "helper@example.com", "helper")
    skill_id = repository.add_skill(conn, "Python")
    match_id = repository.add_match(conn, learner, helper, skill_id)
    assert repository.repository_get_match_local(conn, match_id)["status"] == "Requested"
    assert repository.update_match_status_with_check(conn, match_id, "Accepted", helper)
    with pytest.raises(ValueError):
        repository.update_match_status_with_check(conn, match_id, "Requested", helper)
    with pytest.raises(KeyError):
        repository.update_match_status_with_check(conn, match_id + 999, "Accepted", helper)
    assert repository.repository_get_match_local(conn, match_id + 999) is None
    assert repository.delete_skill(conn, skill_id) is False
    unused = repository.add_skill(conn, "Unused")
    assert repository.delete_skill(conn, unused)
    assert repository.delete_skill(conn, unused) is False
