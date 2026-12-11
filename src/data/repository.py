"""Repository: the only module that runs SQL for CodePeer."""

import sqlite3


def add_user(conn: sqlite3.Connection, display_name: str, email: str, password_hash: str | None = None) -> int:
    """Insert a user and return the new user's id."""
    cur = conn.execute(
        "INSERT INTO users (display_name, email, password_hash) VALUES (?, ?, ?)",
        (display_name, email, password_hash),
    )
    conn.commit()
    return cur.lastrowid


def add_skill(conn: sqlite3.Connection, name: str) -> int:
    """Insert a skill and return the new skill's id."""
    cur = conn.execute("INSERT INTO skills (name) VALUES (?)", (name,))
    conn.commit()
    return cur.lastrowid


def save_assessment(
    conn: sqlite3.Connection, user_id: int, skill_id: int, score: int
) -> int:
    """Save one assessment score and return its id."""
    cur = conn.execute(
        "INSERT INTO assessments (user_id, skill_id, score, taken_at) "
        "VALUES (?, ?, ?, datetime('now'))",
        (user_id, skill_id, score),
    )
    conn.commit()
    return cur.lastrowid


def list_assessments(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    """Return all assessments of one user, with the skill name."""
    rows = conn.execute(
        "SELECT a.id, a.score, a.taken_at, s.name AS skill_name "
        "FROM assessments a JOIN skills s ON s.id = a.skill_id "
        "WHERE a.user_id = ? ORDER BY a.taken_at DESC",
        (user_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_candidates(conn: sqlite3.Connection, skill_name: str) -> list[dict]:
    """Return every user's score in one skill, with the active flag.

    The matching rule in viewmodels/matching.py decides who is eligible.
    """
    rows = conn.execute(
        "SELECT u.id AS user_id, s.name AS skill_name, a.score, u.active "
        "FROM assessments a "
        "JOIN users u ON u.id = a.user_id "
        "JOIN skills s ON s.id = a.skill_id "
        "WHERE s.name = ?",
        (skill_name,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_blocked_ids(conn: sqlite3.Connection) -> frozenset[int]:
    """Return the ids of users with an open report against them."""
    rows = conn.execute(
        "SELECT DISTINCT reported_id FROM reports WHERE status = 'Open'"
    ).fetchall()
    return frozenset(row["reported_id"] for row in rows)


def add_match(
    conn: sqlite3.Connection, learner_id: int, helper_id: int, skill_id: int
) -> int:
    """Create a new match request."""
    cur = conn.execute(
        "INSERT INTO matches (learner_id, helper_id, skill_id, status) VALUES (?, ?, ?, 'Requested')",
        (learner_id, helper_id, skill_id),
    )
    conn.commit()
    return cur.lastrowid


def list_matches(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    """List all matches involving a user."""
    rows = conn.execute(
        "SELECT m.id, m.learner_id, m.helper_id, m.skill_id, m.status, "
        "l.display_name AS learner_name, h.display_name AS helper_name "
        "FROM matches m "
        "JOIN users l ON m.learner_id = l.id "
        "JOIN users h ON m.helper_id = h.id "
        "WHERE m.learner_id = ? OR m.helper_id = ?",
        (user_id, user_id),
    ).fetchall()
    return [dict(row) for row in rows]


def update_match_status(conn: sqlite3.Connection, match_id: int, status: str) -> bool:
    """Update the status of a match. Returns True if a row was updated."""
    valid = ("Requested", "Accepted", "Declined", "Completed")
    if status not in valid:
        raise ValueError(f"Invalid status {status!r}; must be one of {valid}")
    cur = conn.execute(
        "UPDATE matches SET status = ? WHERE id = ?", (status, match_id)
    )
    conn.commit()
    return cur.rowcount > 0


def get_match(conn: sqlite3.Connection, match_id: int) -> dict | None:
    """Return one match by id, or None if not found."""
    row = conn.execute(
        "SELECT m.id, m.learner_id, m.helper_id, m.skill_id, m.status, "
        "l.display_name AS learner_name, h.display_name AS helper_name "
        "FROM matches m "
        "JOIN users l ON m.learner_id = l.id "
        "JOIN users h ON m.helper_id = h.id "
        "WHERE m.id = ?",
        (match_id,),
    ).fetchone()
    return dict(row) if row else None
