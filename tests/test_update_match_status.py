import sqlite3

import pytest

from src.auth import hash_password
from src.data.db import create_schema
from src.data.repository import add_match, add_skill, add_user
from src.services.match_service import InvalidTransition, update_match_status_with_check


def test_valid_transition_requested_to_accepted(tmp_path):
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    create_schema(conn)

    u1 = add_user(conn, "Learner", "learner@test.com", hash_password("password123"))
    u2 = add_user(conn, "Helper", "helper@test.com", hash_password("password123"))
    skill_id = add_skill(conn, "Python")
    match_id = add_match(conn, u1, u2, skill_id)

    result = update_match_status_with_check(conn, match_id, "Accepted")
    assert result is True

    match = conn.execute("SELECT status FROM matches WHERE id = ?", (match_id,)).fetchone()
    assert match["status"] == "Accepted"

    conn.close()


def test_invalid_transition_requested_to_completed(tmp_path):
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    create_schema(conn)

    u1 = add_user(conn, "Learner", "learner@test.com", hash_password("password123"))
    u2 = add_user(conn, "Helper", "helper@test.com", hash_password("password123"))
    skill_id = add_skill(conn, "Python")
    match_id = add_match(conn, u1, u2, skill_id)

    with pytest.raises(InvalidTransition):
        update_match_status_with_check(conn, match_id, "Completed")

    conn.close()