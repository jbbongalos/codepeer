from src.auth import hash_password
from src.data.db import connect, create_schema
from src.data.repository import (
    add_skill,
    add_user,
    get_blocked_ids,
    get_candidates,
    list_assessments,
    save_assessment,
)


def make_conn():
    """Create a fresh in-memory database for each test."""
    conn = connect(":memory:")
    create_schema(conn)
    return conn


def test_saved_assessment_can_be_listed():
    conn = make_conn()
    user_id = add_user(conn, "Ana", "ana@example.com", hash_password("password123"))
    skill_id = add_skill(conn, "Python loops")

    save_assessment(conn, user_id, skill_id, 45)

    rows = list_assessments(conn, user_id)
    assert len(rows) == 1
    assert rows[0]["score"] == 45
    assert rows[0]["skill_name"] == "Python loops"


def test_assessments_belong_to_their_own_user():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com", hash_password("password123"))
    ben = add_user(conn, "Ben", "ben@example.com", hash_password("password123"))
    skill_id = add_skill(conn, "SQL joins")

    save_assessment(conn, ana, skill_id, 60)

    assert list_assessments(conn, ben) == []


def test_get_candidates_returns_scores_for_one_skill():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com", hash_password("password123"))
    ben = add_user(conn, "Ben", "ben@example.com", hash_password("password123"))
    loops = add_skill(conn, "Python loops")
    joins = add_skill(conn, "SQL joins")

    save_assessment(conn, ana, loops, 90)
    save_assessment(conn, ben, loops, 70)
    save_assessment(conn, ben, joins, 60)

    rows = get_candidates(conn, "Python loops")

    assert len(rows) == 2
    assert {r["user_id"] for r in rows} == {ana, ben}
    # Case-insensitive: typed skill casing does not matter.
    assert get_candidates(conn, "python loops") == rows


def test_blocked_ids_come_from_open_reports_only():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com", hash_password("password123"))
    ben = add_user(conn, "Ben", "ben@example.com", hash_password("password123"))
    conn.execute(
        "INSERT INTO reports (reporter_id, reported_id, reason, status) "
        "VALUES (?, ?, 'spam', 'Open')",
        (ana, ben),
    )
    conn.commit()

    assert get_blocked_ids(conn) == frozenset({ben})


def test_match_counts_returns_correct_totals():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com", hash_password("password123"))
    ben = add_user(conn, "Ben", "ben@example.com", hash_password("password123"))
    skill_id = add_skill(conn, "Python loops")

    from src.data.repository import add_match, update_match_status
    m1 = add_match(conn, ana, ben, skill_id)
    m2 = add_match(conn, ben, ana, skill_id)
    update_match_status(conn, m1, "Accepted")
    update_match_status(conn, m2, "Declined")

    from src.data.repository import match_counts
    counts = match_counts(conn, ana)
    assert counts["Requested"] == 0
    assert counts["Accepted"] == 1
    assert counts["Declined"] == 1
    assert counts["Completed"] == 0
    assert counts["total"] == 2


def test_request_match_raises_on_self_request():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com", hash_password("password123"))
    skill_id = add_skill(conn, "Python loops")

    import pytest

    from src.services.match_service import SeparationOfDutiesError, request_match
    with pytest.raises(SeparationOfDutiesError):
        request_match(conn, ana, ana, skill_id)


def test_request_match_saves_match():
    from src.data.repository import save_assessment

    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com", hash_password("password123"))
    ben = add_user(conn, "Ben", "ben@example.com", hash_password("password123"))
    skill_id = add_skill(conn, "Python loops")
    save_assessment(conn, ana, skill_id, 45)
    save_assessment(conn, ben, skill_id, 90)

    from src.services.match_service import request_match
    match_id = request_match(conn, ana, ben, skill_id)
    assert match_id is not None and match_id > 0

    from src.data.repository import list_matches
    matches = list_matches(conn, ana)
    assert len(matches) == 1
    assert matches[0]["status"] == "Requested"


def test_list_matches_includes_skill_name():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com", hash_password("password123"))
    ben = add_user(conn, "Ben", "ben@example.com", hash_password("password123"))
    skill_id = add_skill(conn, "Python loops")

    from src.data.repository import add_match, list_matches

    add_match(conn, ana, ben, skill_id)
    matches = list_matches(conn, ana)
    assert matches[0]["skill_name"] == "Python loops"
