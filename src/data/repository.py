"""Repository: the only module that runs SQL for CodePeer."""

import logging
import sqlite3

logger = logging.getLogger("CodePeer")


def get_user_by_email(conn: sqlite3.Connection, email: str) -> dict | None:
    """Return the user row for an email, or None if not registered."""
    row = conn.execute(
        "SELECT id, display_name, email, active FROM users WHERE email = ?",
        (email,),
    ).fetchone()
    return dict(row) if row else None


def add_user(conn: sqlite3.Connection, display_name: str, email: str, password_hash: str) -> int:
    """Insert a user with hashed password and return the new user's id."""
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


def get_skill_id(conn: sqlite3.Connection, name: str) -> int | None:
    """Return the id of a skill by name, or None if it does not exist."""
    row = conn.execute("SELECT id FROM skills WHERE name = ?", (name,)).fetchone()
    return row["id"] if row else None


def list_skills(conn: sqlite3.Connection) -> list[str]:
    """Return all skill names."""
    rows = conn.execute("SELECT name FROM skills ORDER BY name").fetchall()
    return [row["name"] for row in rows]


def list_users(conn: sqlite3.Connection) -> list[dict]:
    """Return all users."""
    rows = conn.execute(
        "SELECT id, display_name, email, active FROM users ORDER BY id"
    ).fetchall()
    return [dict(row) for row in rows]


def save_assessment(
    conn: sqlite3.Connection, user_id: int, skill_id: int, score: int
) -> int:
    """Save one assessment score and return its id."""
    try:
        cur = conn.execute(
            "INSERT INTO assessments (user_id, skill_id, score, taken_at) "
            "VALUES (?, ?, ?, datetime('now'))",
            (user_id, skill_id, score),
        )
        conn.commit()
        return cur.lastrowid
    except Exception as exc:
        logger.error("save_assessment failed: %s", exc)
        raise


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
        "s.name AS skill_name, "
        "l.display_name AS learner_name, h.display_name AS helper_name "
        "FROM matches m "
        "JOIN users l ON m.learner_id = l.id "
        "JOIN users h ON m.helper_id = h.id "
        "JOIN skills s ON m.skill_id = s.id "
        "WHERE m.learner_id = ? OR m.helper_id = ?",
        (user_id, user_id),
    ).fetchall()
    return [dict(row) for row in rows]


def update_match_status(conn: sqlite3.Connection, match_id: int, status: str) -> bool:
    """Update the status of a match. Returns True if a row was updated."""
    valid = ("Requested", "Accepted", "Declined", "Completed")
    if status not in valid:
        raise ValueError(f"Invalid status {status!r}; must be one of {valid}")
    try:
        cur = conn.execute(
            "UPDATE matches SET status = ? WHERE id = ?", (status, match_id)
        )
        conn.commit()
        return cur.rowcount > 0
    except Exception as exc:
        logger.error("update_match_status failed: %s", exc)
        raise


def match_counts(conn: sqlite3.Connection, user_id: int) -> dict:
    """Return counts of matches by status for a user."""
    counts = {"Requested": 0, "Accepted": 0, "Declined": 0, "Completed": 0}
    total = 0
    rows = conn.execute(
        "SELECT status FROM matches WHERE learner_id = ? OR helper_id = ?",
        (user_id, user_id),
    ).fetchall()
    for row in rows:
        status = row["status"]
        if status in counts:
            counts[status] += 1
        total += 1
    counts["total"] = total
    return counts


def get_match(conn: sqlite3.Connection, match_id: int) -> dict | None:
    """Return one match by id, or None if not found."""
    row = conn.execute(
        "SELECT m.id, m.learner_id, m.helper_id, m.skill_id, m.status, "
        "s.name AS skill_name, "
        "l.display_name AS learner_name, h.display_name AS helper_name "
        "FROM matches m "
        "JOIN users l ON m.learner_id = l.id "
        "JOIN users h ON m.helper_id = h.id "
        "JOIN skills s ON m.skill_id = s.id "
        "WHERE m.id = ?",
        (match_id,),
    ).fetchone()
    return dict(row) if row else None
