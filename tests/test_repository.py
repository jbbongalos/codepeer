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
    user_id = add_user(conn, "Ana", "ana@example.com")
    skill_id = add_skill(conn, "Python loops")

    save_assessment(conn, user_id, skill_id, 45)

    rows = list_assessments(conn, user_id)
    assert len(rows) == 1
    assert rows[0]["score"] == 45
    assert rows[0]["skill_name"] == "Python loops"


def test_assessments_belong_to_their_own_user():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com")
    ben = add_user(conn, "Ben", "ben@example.com")
    skill_id = add_skill(conn, "SQL joins")

    save_assessment(conn, ana, skill_id, 60)

    assert list_assessments(conn, ben) == []


def test_get_candidates_returns_scores_for_one_skill():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com")
    ben = add_user(conn, "Ben", "ben@example.com")
    loops = add_skill(conn, "Python loops")
    joins = add_skill(conn, "SQL joins")

    save_assessment(conn, ana, loops, 90)
    save_assessment(conn, ben, loops, 70)
    save_assessment(conn, ben, joins, 60)

    rows = get_candidates(conn, "Python loops")

    assert len(rows) == 2
    assert {r["user_id"] for r in rows} == {ana, ben}


def test_blocked_ids_come_from_open_reports_only():
    conn = make_conn()
    ana = add_user(conn, "Ana", "ana@example.com")
    ben = add_user(conn, "Ben", "ben@example.com")
    conn.execute(
        "INSERT INTO reports (reporter_id, reported_id, reason, status) "
        "VALUES (?, ?, 'spam', 'Open')",
        (ana, ben),
    )
    conn.commit()

    assert get_blocked_ids(conn) == frozenset({ben})
