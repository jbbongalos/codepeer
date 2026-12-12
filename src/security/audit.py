"""Tamper-evident audit log for CodePeer (IAS S6).

Every protected operation writes one row to ``audit_log``. Rows form an
HMAC chain: each row stores ``entry_hmac`` computed from the previous
row's HMAC plus the row contents, keyed with CODEPEER_AUDIT_KEY. Editing
or deleting any earlier row breaks ``verify_chain``.

``log_event`` never raises: an audit failure must not crash the app, but
it is logged loudly so it is visible in the app log.
"""

import json
import logging
import sqlite3

if __package__ == "src.security":
    from src.security import crypto
else:
    from security import crypto

logger = logging.getLogger("CodePeer")


def _chain_message(prev_hmac, actor_id, action, target, details, created_at):
    """Build the canonical message that is HMACed for one audit row."""
    return "|".join(
        [
            prev_hmac or "",
            str(actor_id),
            action,
            target or "",
            json.dumps(details or {}, sort_keys=True),
            created_at or "",
        ]
    )


def log_event(conn, actor_id, action, target="", details=None, audit_key=None, db_path=None):
    """Append one entry to the audit chain. Returns the new row id or None."""
    try:
        if audit_key is None:
            audit_key = crypto.load_keys(db_path)["audit_key"]
        prev = conn.execute(
            "SELECT entry_hmac FROM audit_log ORDER BY id DESC LIMIT 1"
        ).fetchone()
        prev_hmac = prev["entry_hmac"] if prev else ""
        row = conn.execute("SELECT datetime('now') AS now").fetchone()
        created_at = row["now"]
        message = _chain_message(
            prev_hmac, actor_id, action, target, details, created_at
        )
        entry_hmac = crypto.compute_hmac(audit_key, message)
        cur = conn.execute(
            "INSERT INTO audit_log "
            "(actor_id, action, target, details_json, prev_hmac, entry_hmac, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                actor_id,
                action,
                target,
                json.dumps(details or {}, sort_keys=True),
                prev_hmac,
                entry_hmac,
                created_at,
            ),
        )
        conn.commit()
        return cur.lastrowid
    except (sqlite3.Error, OSError, RuntimeError) as exc:
        logger.error("Audit log write failed (%s): %s", action, exc)
        return None


def verify_chain(conn, audit_key=None, db_path=None) -> bool:
    """Recompute the whole chain. True only if every link still matches."""
    try:
        if audit_key is None:
            audit_key = crypto.load_keys(db_path)["audit_key"]
    except RuntimeError:
        return False
    rows = conn.execute(
        "SELECT * FROM audit_log ORDER BY id ASC"
    ).fetchall()
    prev_hmac = ""
    for row in rows:
        if row["prev_hmac"] != prev_hmac:
            return False
        try:
            details = json.loads(row["details_json"] or "{}")
        except ValueError:
            return False
        expected = crypto.compute_hmac(
            audit_key,
            _chain_message(
                prev_hmac,
                row["actor_id"],
                row["action"],
                row["target"],
                details,
                row["created_at"],
            ),
        )
        if expected != row["entry_hmac"]:
            return False
        prev_hmac = row["entry_hmac"]
    return True


def list_events(conn, limit=200) -> list[dict]:
    """Return the newest audit rows first (auditor view)."""
    rows = conn.execute(
        "SELECT a.*, u.display_name AS actor_name "
        "FROM audit_log a LEFT JOIN users u ON u.id = a.actor_id "
        "ORDER BY a.id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]
