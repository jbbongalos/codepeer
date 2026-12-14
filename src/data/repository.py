"""Repository: the only module that runs SQL for CodePeer."""

import logging
import sqlite3

logger = logging.getLogger("CodePeer")


def email_blind_index(email: str) -> str | None:
    """HMAC blind index for an email, or None when keys are unavailable."""
    try:
        try:
            from src.security import crypto
        except ImportError:
            from security import crypto  # type: ignore
        keys = crypto.load_keys()
        return crypto.compute_hmac(
            keys["audit_key"], (email or "").strip().lower()
        )
    except Exception:  # noqa: BLE001 - callers fall back to stored email
        return None


def redacted_email_for_hmac(blind: str) -> str:
    """Unique placeholder stored in the email column instead of plaintext."""
    return f"u-{blind[:24]}@redacted.invalid"


def _stored_email(email: str) -> tuple[str, str | None]:
    """Return (stored_email, blind_index) protecting the plaintext email."""
    blind = email_blind_index(email)
    if blind:
        return redacted_email_for_hmac(blind), blind
    return email, None


def get_user_by_email(conn: sqlite3.Connection, email: str) -> dict | None:
    """Return the user row for an email, or None if not registered.

    Looks up by blind index first, then by the legacy plaintext column
    for rows not yet migrated.
    """
    blind = email_blind_index(email)
    row = None
    if blind:
        row = conn.execute(
            "SELECT id, display_name, email, email_hmac, active "
            "FROM users WHERE email_hmac = ?",
            (blind,),
        ).fetchone()
    if row is None:
        row = conn.execute(
            "SELECT id, display_name, email, email_hmac, active "
            "FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    return dict(row) if row else None


def add_user(
    conn: sqlite3.Connection,
    display_name: str,
    email: str,
    password_hash: str,
    role: str = "student",
    email_encrypted: str | None = None,
) -> int:
    """Insert a user with a hash and optional encrypted email copy.

    Only the blind index and a redacted placeholder are stored for the
    email when keys are available; plaintext is the fallback otherwise.
    """
    stored_email, blind = _stored_email(email)
    cur = conn.execute(
        "INSERT INTO users "
        "(display_name, email, email_hmac, password_hash, role, email_encrypted) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (display_name, stored_email, blind, password_hash, role, email_encrypted),
    )
    conn.commit()
    return cur.lastrowid


def count_users(conn: sqlite3.Connection) -> int:
    """Return the number of registered accounts, active or inactive."""
    row = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()
    return int(row["count"])


def get_session_credentials(
    conn: sqlite3.Connection, user_id: int
) -> dict | None:
    """Return the session token and expiry for session revocation checks."""
    row = conn.execute(
        "SELECT session_token, session_expires FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def revoke_session(
    conn: sqlite3.Connection, user_id: int, expected_token_digest: str
) -> bool:
    """Clear a session only if its stored token digest matches."""
    cur = conn.execute(
        "UPDATE users SET session_token = NULL, session_expires = NULL "
        "WHERE id = ? AND session_token = ?",
        (user_id, expected_token_digest),
    )
    conn.commit()
    return cur.rowcount == 1


def add_skill(conn: sqlite3.Connection, name: str) -> int:
    """Insert a skill and return the new skill's id."""
    cur = conn.execute("INSERT INTO skills (name) VALUES (?)", (name,))
    conn.commit()
    return cur.lastrowid


def get_skill_id(conn: sqlite3.Connection, name: str) -> int | None:
    """Return the id of a skill by name, or None if it does not exist."""
    row = conn.execute(
        "SELECT id FROM skills WHERE lower(name) = lower(?)", (name,)
    ).fetchone()
    return row["id"] if row else None


def skill_exists(conn: sqlite3.Connection, skill_id: int) -> bool:
    """Return whether a skill identifier exists."""
    return conn.execute(
        "SELECT 1 FROM skills WHERE id = ?", (skill_id,)
    ).fetchone() is not None


def list_skills(conn: sqlite3.Connection) -> list[str]:
    """Return all skill names."""
    rows = conn.execute("SELECT name FROM skills ORDER BY name").fetchall()
    return [row["name"] for row in rows]


def list_users(conn: sqlite3.Connection) -> list[dict]:
    """Return all users."""
    rows = conn.execute(
        "SELECT id, display_name, email, email_hmac, email_encrypted, role, active, session_token, session_expires "
        "FROM users ORDER BY id"
    ).fetchall()
    return [dict(row) for row in rows]


def update_user(
    conn: sqlite3.Connection,
    user_id: int,
    display_name: str | None = None,
    email: str | None = None,
    email_encrypted: str | None = None,
    role: str | None = None,
    active: int | None = None,
) -> bool:
    """Update a user's profile fields. Returns True if a row was updated."""
    fields = []
    values = []
    if display_name is not None:
        fields.append("display_name = ?")
        values.append(display_name)
    if email is not None:
        stored_email, blind = _stored_email(email)
        fields.append("email = ?")
        values.append(stored_email)
        fields.append("email_hmac = ?")
        values.append(blind)
    if email_encrypted is not None:
        fields.append("email_encrypted = ?")
        values.append(email_encrypted)
    if role is not None:
        fields.append("role = ?")
        values.append(role)
    if active is not None:
        fields.append("active = ?")
        values.append(active)
    if fields:
        values.append(user_id)
        sql = f"UPDATE users SET {', '.join(fields)} WHERE id = ?"
        cur = conn.execute(sql, values)
        conn.commit()
        return cur.rowcount > 0
    return False


def get_user_preferences(conn: sqlite3.Connection, user_id: int) -> dict:
    """Return a user's saved preferences, with defaults when unset."""
    row = conn.execute(
        "SELECT theme, compact_layout FROM user_preferences WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    if row:
        return dict(row)
    return {"theme": "light", "compact_layout": 0}


def set_user_theme(conn: sqlite3.Connection, user_id: int, theme: str) -> bool:
    """Save a user's theme preference (light/dark)."""
    conn.execute(
        "INSERT INTO user_preferences (user_id, theme, updated_at) "
        "VALUES (?, ?, datetime('now')) "
        "ON CONFLICT(user_id) DO UPDATE SET "
        "theme = excluded.theme, updated_at = datetime('now')",
        (user_id, theme),
    )
    conn.commit()
    return True


def deactivate_user(conn: sqlite3.Connection, user_id: int) -> bool:
    """Deactivate a user. Returns True if updated."""
    return update_user(conn, user_id, active=0)


def activate_user(conn: sqlite3.Connection, user_id: int) -> bool:
    """Reactivate a user. Returns True if updated."""
    return update_user(conn, user_id, active=1)


def set_user_password(conn: sqlite3.Connection, user_id: int, password_hash: str) -> bool:
    """Set a new password hash; clear lockout and revoke the session."""
    cur = conn.execute(
        "UPDATE users SET password_hash = ?, failed_login_attempts = 0, "
        "locked_until = NULL, session_token = NULL, session_expires = NULL "
        "WHERE id = ?",
        (password_hash, user_id),
    )
    conn.commit()
    return cur.rowcount > 0


def count_active_admins(conn: sqlite3.Connection) -> int:
    """Return how many active administrator accounts exist."""
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM users WHERE role = 'admin' AND active = 1"
    ).fetchone()
    return int(row["c"])


def set_user_role(conn: sqlite3.Connection, user_id: int, role: str) -> bool:
    """Set a user's role. Returns True if a row was updated."""
    cur = conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
    conn.commit()
    return cur.rowcount > 0


def set_user_active(conn: sqlite3.Connection, user_id: int, active: bool) -> bool:
    """Activate or deactivate an account and revoke its current session."""
    cur = conn.execute(
        "UPDATE users SET active = ?, session_token = NULL, session_expires = NULL "
        "WHERE id = ?",
        (int(bool(active)), user_id),
    )
    conn.commit()
    return cur.rowcount > 0


def set_email_blind_index(
    conn: sqlite3.Connection, user_id: int, plaintext_email: str
) -> bool:
    """Backfill a legacy row: store blind index + redacted placeholder."""
    blind = email_blind_index(plaintext_email)
    if not blind:
        return False
    cur = conn.execute(
        "UPDATE users SET email = ?, email_hmac = ? WHERE id = ?",
        (redacted_email_for_hmac(blind), blind, user_id),
    )
    conn.commit()
    return cur.rowcount > 0


def get_user_by_id(conn: sqlite3.Connection, user_id: int) -> dict | None:
    """Return the public user row by id, or None if not found."""
    row = conn.execute(
        "SELECT id, display_name, email, email_hmac, email_encrypted, role, active, session_token, session_expires "
        "FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def get_auth_user_by_email(conn: sqlite3.Connection, email: str) -> dict | None:
    """Return the full authentication row for login, or None if not registered.

    Blind-index lookup first, then legacy plaintext fallback.
    """
    blind = email_blind_index(email)
    row = None
    columns = (
        "id, display_name, email, email_hmac, email_encrypted, password_hash, "
        "role, active, failed_login_attempts, locked_until, "
        "session_token, session_expires"
    )
    if blind:
        row = conn.execute(
            f"SELECT {columns} FROM users WHERE email_hmac = ?",
            (blind,),
        ).fetchone()
    if row is None:
        row = conn.execute(
            f"SELECT {columns} FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    return dict(row) if row else None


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
    """Return the latest score of each eligible student/helper in a skill.

    The matching rule in viewmodels/matching.py decides who is eligible.
    """
    rows = conn.execute(
        "WITH ranked_assessments AS ("
        "SELECT a.user_id, a.skill_id, a.score, a.taken_at, a.id, "
        "ROW_NUMBER() OVER (PARTITION BY a.user_id, a.skill_id "
        "ORDER BY a.taken_at DESC, a.id DESC) AS row_num "
        "FROM assessments a) "
        "SELECT u.id AS user_id, s.name AS skill_name, ra.score, u.active "
        "FROM ranked_assessments ra "
        "JOIN users u ON u.id = ra.user_id "
        "JOIN skills s ON s.id = ra.skill_id "
        "WHERE lower(s.name) = lower(?) AND ra.row_num = 1 "
        "AND u.role IN ('student', 'helper')",
        (skill_name,),
    ).fetchall()
    return [dict(row) for row in rows]


def has_qualifying_assessment(
    conn: sqlite3.Connection, user_id: int, skill_id: int, minimum_score: int
) -> bool:
    """Return whether a user has a score at/above the helper threshold."""
    row = conn.execute(
        "SELECT 1 FROM assessments WHERE user_id = ? AND skill_id = ? "
        "AND score >= ? LIMIT 1",
        (user_id, skill_id, minimum_score),
    ).fetchone()
    return row is not None


def get_latest_assessment_score(
    conn: sqlite3.Connection, user_id: int, skill_id: int
) -> int | None:
    """Return the latest score for a user's skill, or None when unassessed."""
    row = conn.execute(
        "SELECT score FROM assessments WHERE user_id = ? AND skill_id = ? "
        "ORDER BY taken_at DESC, id DESC LIMIT 1",
        (user_id, skill_id),
    ).fetchone()
    return int(row["score"]) if row else None


def has_active_match_request(
    conn: sqlite3.Connection, learner_id: int, helper_id: int, skill_id: int
) -> bool:
    """Return whether this pair already has an open request for the skill."""
    row = conn.execute(
        "SELECT 1 FROM matches WHERE learner_id = ? AND helper_id = ? "
        "AND skill_id = ? AND status IN ('Requested', 'Accepted') LIMIT 1",
        (learner_id, helper_id, skill_id),
    ).fetchone()
    return row is not None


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


def record_failed_login(
    conn: sqlite3.Connection, user_id: int, locked_until: str | None
) -> None:
    """Increment the failed-login counter and optionally set the lockout."""
    conn.execute(
        "UPDATE users SET failed_login_attempts = failed_login_attempts + 1, "
        "locked_until = ? WHERE id = ?",
        (locked_until, user_id),
    )
    conn.commit()


def reset_login_attempts(conn: sqlite3.Connection, user_id: int) -> None:
    """Clear the failed-login counter and any lockout after a good login."""
    conn.execute(
        "UPDATE users SET failed_login_attempts = 0, locked_until = NULL "
        "WHERE id = ?",
        (user_id,),
    )
    conn.commit()


def get_user_permissions(conn: sqlite3.Connection, user_id: int) -> frozenset[str]:
    """Return the permission names granted to a user via their role.

    Permissions are read from the database on every call so that a role
    change or deactivation takes effect immediately.
    Inactive users have no permissions.
    """
    row = conn.execute(
        "SELECT role, active FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if row is None or not row["active"]:
        return frozenset()
    rows = conn.execute(
        "SELECT p.name AS permission_name "
        "FROM role_permissions rp "
        "JOIN permissions p ON p.name = rp.permission_name "
        "WHERE rp.role_name = ?",
        (row["role"],),
    ).fetchall()
    return frozenset(r["permission_name"] for r in rows)


def _clear_expired_lockout(conn: sqlite3.Connection, user: dict) -> None:
    """Clear an expired lockout so the user gets a fresh set of attempts."""
    locked_until = user.get("locked_until")
    if not locked_until:
        return
    row = conn.execute("SELECT datetime('now') AS now").fetchone()
    if locked_until <= row["now"]:
        conn.execute(
            "UPDATE users SET failed_login_attempts = 0, locked_until = NULL "
            "WHERE id = ?",
            (user["id"],),
        )
        conn.commit()
        user["failed_login_attempts"] = 0
        user["locked_until"] = None


def has_permission(
    conn: sqlite3.Connection, user_id: int, permission: str
) -> bool:
    """Return True if the user currently holds the given permission."""
    return permission in get_user_permissions(conn, user_id)


def add_report(
    conn: sqlite3.Connection,
    reporter_id: int,
    reported_id: int,
    reason: str,
    audit_hmac: str | None = None,
) -> int:
    """File a user report. Returns new report id."""
    cur = conn.execute(
        "INSERT INTO reports (reporter_id, reported_id, reason, status, audit_hmac) "
        "VALUES (?, ?, ?, 'Open', ?)",
        (reporter_id, reported_id, reason, audit_hmac),
    )
    conn.commit()
    return cur.lastrowid


def list_reports(conn: sqlite3.Connection) -> list[dict]:
    """Return all user reports."""
    rows = conn.execute(
        "SELECT r.id, r.reporter_id, r.reported_id, r.reason, r.status, r.audit_hmac, "
        "u_reporter.display_name AS reporter_name, "
        "u_reported.display_name AS reported_name "
        "FROM reports r "
        "JOIN users u_reporter ON u_reporter.id = r.reporter_id "
        "JOIN users u_reported ON u_reported.id = r.reported_id "
        "ORDER BY r.id DESC"
    ).fetchall()
    return [dict(row) for row in rows]


def resolve_report(conn: sqlite3.Connection, report_id: int) -> bool:
    """Mark a report as Resolved. Returns True if a row was updated."""
    cur = conn.execute(
        "UPDATE reports SET status = 'Resolved' WHERE id = ? AND status = 'Open'",
        (report_id,),
    )
    conn.commit()
    return cur.rowcount > 0


def update_match_status_with_check(
    conn: sqlite3.Connection,
    match_id: int,
    new_status: str,
    actor_id: int,
    audit_event: str | None = None,
    audit_target: str | None = None,
    audit_details: dict | None = None,
) -> bool:
    """Update match status enforcing separation of duties and transition rules.

    Only the helper (or an admin) may accept a match; the learner who
    requested it may not approve their own request. Writes an audit entry
    when audit_event is provided.
    """
    match = repository_get_match_local(conn, match_id)
    if match is None:
        raise KeyError(f"Match {match_id} not found")
    current = match["status"]
    transitions = {
        "Requested": {"Accepted", "Declined"},
        "Accepted": {"Completed"},
        "Declined": {"Requested"},
        "Completed": set(),
    }
    if new_status not in transitions.get(current, set()):
        raise ValueError(f"Invalid change from {current!r} to {new_status!r}")
    if new_status == "Accepted" and actor_id == match["learner_id"]:
        raise PermissionError(
            "The requester may not approve their own match request."
        )
    # Ownership/lease: any user may decline/complete their own involvements,
    # but non-admin actors must be party to the match.
    if actor_id not in (match["learner_id"], match["helper_id"]):
        try:
            from src.security.rbac import has_permission as _rbac_has_perm
        except ImportError:
            from security.rbac import has_permission as _rbac_has_perm  # type: ignore
        if not _rbac_has_perm(conn, actor_id, "match.view_all"):
            raise PermissionError(
                "You are not a party to this match and lack admin permission."
            )
    try:
        cur = conn.execute(
            "UPDATE matches SET status = ? WHERE id = ?", (new_status, match_id)
        )
        conn.commit()
        updated = cur.rowcount > 0
    except Exception as exc:
        logger.error("update_match_status_with_check failed: %s", exc)
        raise
    return updated


def delete_skill(conn: sqlite3.Connection, skill_id: int) -> bool:
    """Delete a skill if no assessments/matches reference it. Returns True if deleted."""
    referenced = conn.execute(
        "SELECT COUNT(*) AS c FROM assessments WHERE skill_id = ? UNION ALL "
        "SELECT COUNT(*) FROM matches WHERE skill_id = ?",
        (skill_id, skill_id),
    ).fetchall()
    total = sum(row["c"] for row in referenced)
    if total:
        return False
    cur = conn.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
    conn.commit()
    return cur.rowcount > 0


def repository_get_match_local(conn: sqlite3.Connection, match_id: int) -> dict | None:
    """Return one match by id (internal helper for with_check)."""
    row = conn.execute(
        "SELECT m.id, m.learner_id, m.helper_id, m.skill_id, m.status, "
        "s.name AS skill_name "
        "FROM matches m "
        "JOIN skills s ON s.id = m.skill_id "
        "WHERE m.id = ?",
        (match_id,),
    ).fetchone()
    return dict(row) if row else None
