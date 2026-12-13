"""Permission-checked read operations for views and ViewModels.

Reads go through the same service gate as writes: the actor must hold a
permission that covers the data being loaded, permissions are read fresh
from the database, and returned user rows are sanitized (no password
hashes, session tokens, or encrypted-email fields; emails masked).
"""

import logging

try:
    from src.data import repository
    from src.security import crypto
    from src.security.rbac import PermissionDeniedError, has_permission
except ImportError:  # Running with src/ itself on sys.path
    from data import repository  # type: ignore
    from security import crypto  # type: ignore
    from security.rbac import PermissionDeniedError, has_permission  # type: ignore

logger = logging.getLogger("CodePeer")


def _require_any(conn, actor_id, permissions, action):
    """Allow when the actor holds at least one of ``permissions``."""
    if actor_id and any(has_permission(conn, actor_id, p) for p in permissions):
        return
    logger.warning(
        "Permission denied: user_id=%s action=%s needs any of %s",
        actor_id, action, permissions,
    )
    if isinstance(actor_id, int):
        try:
            from src.security import audit
        except ImportError:  # src/ on sys.path
            from security import audit  # type: ignore
        audit.log_event(
            conn, actor_id, "permission_denied", action,
            {"permissions": list(permissions)},
        )
    raise PermissionDeniedError(
        f"User {actor_id} lacks permission for {action}."
    )


def _sanitize_user(user, fernet=None):
    """Strip secrets from a user row and mask the email for display."""
    clean = dict(user)
    clean.pop("password_hash", None)
    clean.pop("session_token", None)
    clean.pop("session_expires", None)
    clean.pop("email_encrypted", None)
    clean.pop("email_hmac", None)
    plain = None
    if fernet is not None:
        plain = crypto.decrypt_field(fernet, user.get("email_encrypted"))
    clean["email"] = crypto.mask_email(plain or user.get("email") or "")
    return clean


def list_users_for_actor(conn, actor_id):
    """List sanitized users; requires peer.find or skill.view."""
    _require_any(conn, actor_id, ("peer.find", "skill.view"), "user.list")
    try:
        fernet = crypto.get_fernet(crypto.load_keys())
    except Exception:  # noqa: BLE001 - mask stored value on key failure
        fernet = None
    return [
        _sanitize_user(u, fernet) for u in repository.list_users(conn)
    ]


def load_assessments_overview(conn, actor_id):
    """Load the skill-library assessment overview.

    Requires skill.view (library) or assessment.view_all. Returns rows
    with user_id, skill name, score, and timestamp only.
    """
    _require_any(
        conn, actor_id, ("skill.view", "assessment.view_all"),
        "assessment.overview",
    )
    overview = []
    for user in repository.list_users(conn):
        for row in repository.list_assessments(conn, user["id"]):
            overview.append(
                {
                    "id": row["id"],
                    "user_id": user["id"],
                    "skill_name": row["skill_name"],
                    "score": row["score"],
                    "taken_at": row["taken_at"],
                }
            )
    return overview


def list_assessments_for_actor(conn, actor_id, owner_id):
    """List one user's assessments: own records, or view_all for others."""
    if actor_id == owner_id:
        _require_any(conn, actor_id, ("assessment.view_own",), "assessment.view_own")
    else:
        _require_any(conn, actor_id, ("assessment.view_all",), "assessment.view_all")
    return repository.list_assessments(conn, owner_id)


def find_candidates(conn, actor_id, skill_name):
    """Find peer candidates for a skill; requires peer.find."""
    _require_any(conn, actor_id, ("peer.find",), "peer.find")
    return repository.get_candidates(conn, skill_name)


def list_skills_for_actor(conn, actor_id):
    """List skill names; requires skill.view."""
    _require_any(conn, actor_id, ("skill.view",), "skill.view")
    return repository.list_skills(conn)


def get_blocked_ids_for_actor(conn, actor_id):
    """Ids of users with open reports; requires peer.find or skill.view."""
    _require_any(conn, actor_id, ("peer.find", "skill.view"), "report.blocked_ids")
    return repository.get_blocked_ids(conn)


def list_reports_for_moderator(conn, actor_id):
    """List reports for moderation; requires report.moderate."""
    _require_any(conn, actor_id, ("report.moderate",), "report.list")
    return repository.list_reports(conn)
