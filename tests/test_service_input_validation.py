"""Backend validation tests for user-editable service inputs."""

import sqlite3

import pytest

from src.auth import hash_password
from src.data.db import connect, create_schema
from src.data.repository import add_skill, add_user, save_assessment
from src.security.auth import AuthenticationError, authenticate, get_session_user
from src.services.admin_service import add_skill as admin_add_skill
from src.services.admin_service import (
    create_assessment,
    create_user,
    report_user,
    restore_backup,
    set_user_active,
)
from src.services.auth_service import logout_user
from src.services.match_service import request_match

STRONG = "Ana-strong-pass-2026"


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    connection = connect(":memory:")
    create_schema(connection)
    try:
        yield connection
    finally:
        connection.close()


def make_user(conn, email, role="student"):
    return add_user(conn, email.split("@")[0], email, hash_password(STRONG), role)


def test_admin_create_user_validates_name_email_role_and_duplicates(conn):
    admin = make_user(conn, "admin@example.com", "admin")
    with pytest.raises(ValueError, match="display name"):
        create_user(conn, admin, "  ", "new@example.com", STRONG)
    with pytest.raises(ValueError, match="valid email"):
        create_user(conn, admin, "New", "new@.com", STRONG)
    with pytest.raises(ValueError, match="already exists"):
        create_user(conn, admin, "Duplicate", "ADMIN@example.com", STRONG)
    with pytest.raises(ValueError, match="valid user role"):
        create_user(conn, admin, "New", "new@example.com", STRONG, role="root")


def test_skill_input_rejects_empty_oversized_and_case_insensitive_duplicate(conn):
    helper = make_user(conn, "helper@example.com", "helper")
    with pytest.raises(ValueError, match="skill name"):
        admin_add_skill(conn, helper, "  ")
    with pytest.raises(ValueError, match="80 characters"):
        admin_add_skill(conn, helper, "S" * 81)
    admin_add_skill(conn, helper, "Rust")
    with pytest.raises(ValueError, match="already in the library"):
        admin_add_skill(conn, helper, " rust ")


def test_report_input_rejects_blank_long_self_and_unknown_target(conn):
    reporter = make_user(conn, "reporter@example.com")
    target = make_user(conn, "target@example.com")
    with pytest.raises(ValueError, match="reason"):
        report_user(conn, reporter, target, "  ")
    with pytest.raises(ValueError, match="1000 characters"):
        report_user(conn, reporter, target, "x" * 1001)
    with pytest.raises(ValueError, match="own account"):
        report_user(conn, reporter, reporter, "valid reason")
    with pytest.raises(ValueError, match="does not exist"):
        report_user(conn, reporter, 9999, "valid reason")


@pytest.mark.parametrize("score", [True, 80.5, "80", -1, 101])
def test_assessment_rejects_non_integer_or_out_of_range_score(conn, score):
    user = make_user(conn, "user@example.com")
    skill = add_skill(conn, "Python")
    with pytest.raises(ValueError, match="Score"):
        create_assessment(conn, user, user, skill, score)


def test_assessment_rejects_unknown_skill_id(conn):
    user = make_user(conn, "user@example.com")
    with pytest.raises(ValueError, match="skill library"):
        create_assessment(conn, user, user, 9999, 80)


def test_account_status_requires_boolean(conn):
    admin = make_user(conn, "admin@example.com", "admin")
    student = make_user(conn, "student@example.com")
    with pytest.raises(ValueError, match="true or false"):
        set_user_active(conn, admin, student, "false")


def test_restore_backup_rejects_empty_database_without_overwriting_live_data(
    conn, tmp_path
):
    admin = make_user(conn, "admin@example.com", "admin")
    source = tmp_path / "empty.sqlite"
    sqlite3.connect(source).close()

    live_path = tmp_path / "live.sqlite"
    live = connect(str(live_path))
    add_skill(live, "Keep this skill")
    live.close()

    with pytest.raises(ValueError, match="valid CodePeer backup"):
        restore_backup(conn, admin, str(source), str(live_path))

    check = connect(str(live_path))
    try:
        from src.data.repository import list_skills

        assert list_skills(check) == ["Keep this skill"]
    finally:
        check.close()


def test_match_request_requires_strong_active_peer_and_rejects_duplicate(conn):
    learner = make_user(conn, "learner@example.com")
    helper = make_user(conn, "helper@example.com", "helper")
    skill = add_skill(conn, "Python")

    with pytest.raises(ValueError, match="Take an assessment"):
        request_match(conn, learner, helper, skill)

    save_assessment(conn, learner, skill, 45)

    with pytest.raises(ValueError, match="not assessed as strong"):
        request_match(conn, learner, helper, skill)
    save_assessment(conn, helper, skill, 95)
    save_assessment(conn, helper, skill, 79)
    with pytest.raises(ValueError, match="not assessed as strong"):
        request_match(conn, learner, helper, skill)
    save_assessment(conn, helper, skill, 80)
    request_match(conn, learner, helper, skill)
    with pytest.raises(ValueError, match="active request"):
        request_match(conn, learner, helper, skill)


def test_match_request_accepts_assessed_learner_and_strong_peer(conn):
    learner = make_user(conn, "learner@example.com")
    helper = make_user(conn, "helper@example.com", "helper")
    skill = add_skill(conn, "Python")
    save_assessment(conn, learner, skill, 80)
    save_assessment(conn, helper, skill, 95)

    assert request_match(conn, learner, helper, skill) > 0


def test_match_request_rejects_blocked_peer(conn):
    from src.data.repository import add_report

    learner = make_user(conn, "learner@example.com")
    helper = make_user(conn, "helper@example.com", "helper")
    skill = add_skill(conn, "Python")
    save_assessment(conn, learner, skill, 40)
    save_assessment(conn, helper, skill, 95)
    add_report(conn, learner, helper, "Abuse report")

    with pytest.raises(ValueError, match="cannot receive match requests"):
        request_match(conn, learner, helper, skill)


def test_peer_candidates_use_latest_score_and_exclude_non_students(conn):
    from src.data.repository import get_candidates

    helper = make_user(conn, "helper@example.com", "helper")
    auditor = make_user(conn, "auditor@example.com", "auditor")
    skill = add_skill(conn, "Python")
    save_assessment(conn, helper, skill, 95)
    save_assessment(conn, helper, skill, 50)
    save_assessment(conn, auditor, skill, 99)

    candidates = get_candidates(conn, "Python")

    assert candidates == [
        {
            "user_id": helper,
            "skill_name": "Python",
            "score": 50,
            "active": 1,
        }
    ]


def test_login_and_session_reject_wrong_input_types_without_crashing(conn):
    user = make_user(conn, "user@example.com")
    with pytest.raises(AuthenticationError):
        authenticate(conn, None, STRONG)
    with pytest.raises(AuthenticationError):
        authenticate(conn, "user@example.com", None)
    assert get_session_user(conn, True, "token") is None
    assert get_session_user(conn, user, []) is None
    assert logout_user(conn, True, "token") is False
    assert logout_user(conn, user, []) is False
