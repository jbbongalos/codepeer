"""Permission, transition, and audit tests for the database match service."""

import pytest

from src.auth import hash_password
from src.data.db import connect, create_schema
from src.data.repository import add_match, add_skill, add_user, get_match
from src.security import audit
from src.services import db_match_service as service


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    conn = connect(":memory:")
    create_schema(conn)
    learner = add_user(conn, "Learner", "learner@example.com", hash_password("Safe-passphrase-2026"))
    helper = add_user(conn, "Helper", "helper@example.com", hash_password("Safe-passphrase-2026"), role="helper")
    outsider = add_user(conn, "Outsider", "outsider@example.com", hash_password("Safe-passphrase-2026"))
    admin = add_user(conn, "Admin", "admin@example.com", hash_password("Safe-passphrase-2026"), role="admin")
    skill_id = add_skill(conn, "Python")
    match_id = add_match(conn, learner, helper, skill_id)
    yield conn, learner, helper, outsider, admin, match_id
    conn.close()


def test_change_status_happy_path_and_audit(app):
    conn, _, helper, _, _, match_id = app
    assert service.change_status(conn, match_id, "Accepted", helper)
    assert service.change_status(conn, match_id, "Completed", helper)
    assert get_match(conn, match_id)["status"] == "Completed"
    assert audit.verify_chain(conn)


def test_change_status_rejects_invalid_actor_transition_and_missing_match(app):
    conn, learner, helper, outsider, _, match_id = app
    with pytest.raises(service.SeparationOfDutiesError):
        service.change_status(conn, match_id, "Accepted", learner)
    with pytest.raises(PermissionError, match="not a party"):
        service.change_status(conn, match_id, "Declined", outsider)
    with pytest.raises(service.InvalidTransition):
        service.change_status(conn, match_id, "Completed", helper)
    with pytest.raises(service.InvalidTransition):
        service.change_status(conn, match_id, None, helper)
    with pytest.raises(KeyError):
        service.change_status(conn, match_id + 999, "Accepted", helper)


def test_change_status_decline_and_optional_audit_details(app):
    conn, learner, _, _, _, match_id = app
    assert service.change_status(
        conn, match_id, "Declined", learner,
        audit_event="test_decline", audit_target="match",
        audit_details={"source": "test"},
    )
    assert get_match(conn, match_id)["status"] == "Declined"
    assert any(event["action"] == "test_decline" for event in audit.list_events(conn))


def test_read_gates_allow_parties_and_admin_but_deny_outsider(app):
    conn, learner, helper, outsider, admin, match_id = app
    assert service.list_matches_for_actor(conn, learner)[0]["id"] == match_id
    assert service.get_match_for_actor(conn, helper, match_id)["id"] == match_id
    with pytest.raises(PermissionError):
        service.list_matches_for_actor(conn, outsider, learner)
    with pytest.raises(PermissionError):
        service.get_match_for_actor(conn, outsider, match_id)
    assert service.list_matches_for_actor(conn, admin, learner)[0]["id"] == match_id
    with pytest.raises(KeyError):
        service.get_match_for_actor(conn, admin, match_id + 999)


def test_match_counts_require_summary_permission_and_guard_other_users(app):
    conn, learner, _, outsider, admin, _ = app
    assert service.get_match_counts(conn, learner)["total"] == 1
    with pytest.raises(PermissionError):
        service.get_match_counts(conn, learner, outsider)
    assert service.get_match_counts(conn, admin, learner)["total"] == 1


def test_undo_status_restores_valid_prior_status(app):
    conn, _, helper, _, _, match_id = app
    service.change_status(conn, match_id, "Accepted", helper)
    assert service.undo_status(conn, match_id, "Requested", helper)
    assert get_match(conn, match_id)["status"] == "Requested"
    assert audit.verify_chain(conn)


def test_undo_status_rejects_bad_prior_missing_match_and_nonparty(app):
    conn, learner, _, outsider, _, match_id = app
    with pytest.raises(service.InvalidTransition):
        service.undo_status(conn, match_id, "Bogus", learner)
    with pytest.raises(KeyError):
        service.undo_status(conn, match_id + 999, "Requested", learner)
    with pytest.raises(PermissionError, match="participant"):
        service.undo_status(conn, match_id, "Requested", outsider)
    with pytest.raises(service.SeparationOfDutiesError):
        service.undo_status(conn, match_id, "Accepted", learner)
