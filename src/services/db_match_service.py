"""Database-backed match approval workflow for CodePeer.

This is the production service layer that replaces the in-memory
MatchService. All match status changes should pass through here so
that separation of duties, audit logging, and transition rules are
enforced in one place.

Rules:
- Only the helper (or an admin) may accept a match request.
- The learner who requested it may not approve their own request.
- Valid transitions: Requested→Accepted|Declined, Accepted→Completed|Declined,
  Declined→Requested.
- On every successful change, an audit entry is written via audit.log_event().
- A user who is not a party to the match may not change status unless they
  have the "match.view_all" permission (admin).
"""
import logging

if __package__ == "src.services":
    from src.data import repository
    from src.security import audit
    from src.services.match_states import (
        VALID_STATUSES,
        VALID_TRANSITIONS,
        InvalidStateTransition,
        transition_status,
    )
    from src.services.validation import positive_id
else:  # Running with src/ itself on sys.path
    from data import repository
    from security import audit
    from services.match_states import (
        VALID_STATUSES,
        VALID_TRANSITIONS,
        InvalidStateTransition,
        transition_status,
    )
    from services.validation import positive_id

logger = logging.getLogger("CodePeer")

TRANSITIONS = VALID_TRANSITIONS


class InvalidTransition(ValueError):
    """Raised when a match status change is not allowed."""


class SeparationOfDutiesError(PermissionError):
    """Raised when the actor is not allowed to perform the action."""


def change_status(
    conn,
    match_id: int,
    new_status: str,
    actor_id: int,
    audit_event: str = "match_status_change",
    audit_target: str = "match",
    audit_details: dict | None = None,
) -> bool:
    """Enforce SoD and transition rules, then write to the DB and audit.

    Returns True on success. Raises ValueError/ PermissionError on failure.
    """
    match_id = positive_id(match_id, "Match ID")
    actor_id = positive_id(actor_id, "Actor ID")
    if not isinstance(new_status, str):
        raise InvalidTransition("Select a valid match status.")
    match = repository.get_match(conn, match_id)
    if match is None:
        raise KeyError(f"Match {match_id} not found")

    current = match["status"]
    try:
        transition_status(current, new_status)
    except InvalidStateTransition as exc:
        raise InvalidTransition(str(exc)) from exc

    # Separation of duties: only the helper may accept a request.
    if new_status == "Accepted" and actor_id == match["learner_id"]:
        raise SeparationOfDutiesError(
            "The requester may not approve their own match request."
        )
    if new_status == "Accepted" and actor_id != match["helper_id"]:
        raise SeparationOfDutiesError("Only the assigned helper may accept a request.")

    # Permissions are read from the DB on every operation; inactive or
    # unknown users therefore fail closed even if their id is a match party.
    try:
        from src.security.rbac import require_permission
    except ImportError:
        from security.rbac import require_permission
    required = "match.respond" if new_status in {"Accepted", "Declined"} else "match.complete"
    require_permission(conn, actor_id, required)

    # If the actor is neither learner nor helper, they must have
    # match.view_all (admin) permission to modify.
    if actor_id not in (match["learner_id"], match["helper_id"]):
        from src.security.rbac import has_permission as _rbac_has_perm

        if not _rbac_has_perm(conn, actor_id, "match.view_all"):
            raise PermissionError(
                "You are not a party to this match and lack admin permission."
            )
    elif actor_id == match["learner_id"] and new_status == "Completed":
        raise PermissionError("Only the helper may mark a match completed.")

    try:
        repository.update_match_status(conn, match_id, new_status)
    except Exception as exc:
        logger.error("update_match_status failed: %s", exc)
        raise

    # Audit the change
    details = audit_details or {
        "match_id": match_id,
        "current_status": current,
        "new_status": new_status,
        "actor_id": actor_id,
        "learner_id": match["learner_id"],
        "helper_id": match["helper_id"],
    }
    audit.log_event(
        conn,
        actor_id,
        audit_event,
        target=audit_target,
        details=details,
        db_path=None,  # session-local or None → will read from env
    )

    return True


def _require_view_access(conn, actor_id, owner_id=None, match=None):
    """Shared read gate: match.view_own for own records, else view_all."""
    try:
        from src.security.rbac import has_permission
    except ImportError:
        from security.rbac import has_permission
    if has_permission(conn, actor_id, "match.view_all"):
        return
    if owner_id is not None and actor_id == owner_id and has_permission(
        conn, actor_id, "match.view_own"
    ):
        return
    if match is not None and actor_id in (match["learner_id"], match["helper_id"]) \
            and has_permission(conn, actor_id, "match.view_own"):
        return
    raise PermissionError("You don't have permission to view this match data.")


def list_matches_for_actor(conn, actor_id, user_id=None):
    """List matches for ``user_id`` (default: actor) through the gate."""
    owner_id = actor_id if user_id is None else user_id
    _require_view_access(conn, actor_id, owner_id=owner_id)
    return repository.list_matches(conn, owner_id)


def get_match_for_actor(conn, actor_id, match_id):
    """Fetch one match if the actor is a party or holds match.view_all."""
    match = repository.get_match(conn, match_id)
    if match is None:
        raise KeyError(f"Match {match_id} not found")
    _require_view_access(conn, actor_id, match=match)
    return match


def get_match_counts(conn, actor_id, user_id=None):
    """Match counts by status through the summary.view gate."""
    try:
        from src.security.rbac import require_permission
    except ImportError:
        from security.rbac import require_permission
    require_permission(conn, actor_id, "summary.view")
    owner_id = actor_id if user_id is None else user_id
    if owner_id != actor_id:
        _require_view_access(conn, actor_id, owner_id=owner_id)
    return repository.match_counts(conn, owner_id)


def undo_status(conn, match_id: int, prior_status: str, actor_id: int) -> bool:
    """Restore a just-changed status only for a party with current permission."""
    match_id = positive_id(match_id, "Match ID")
    actor_id = positive_id(actor_id, "Actor ID")
    if not isinstance(prior_status, str) or prior_status not in VALID_STATUSES:
        raise InvalidTransition("Unknown prior status.")
    match = repository.get_match(conn, match_id)
    if match is None:
        raise KeyError(f"Match {match_id} not found")
    if actor_id not in (match["learner_id"], match["helper_id"]):
        raise PermissionError("Only a match participant can undo this change.")
    require = "match.respond" if prior_status in {"Requested", "Declined"} else "match.complete"
    try:
        from src.security.rbac import require_permission
    except ImportError:
        from security.rbac import require_permission
    require_permission(conn, actor_id, require)
    if prior_status == "Accepted" and actor_id != match["helper_id"]:
        raise SeparationOfDutiesError("Only the helper may restore an accepted state.")
    repository.update_match_status(conn, match_id, prior_status)
    audit.log_event(conn, actor_id, "match_status_undo", "match", {
        "match_id": match_id, "restored_status": prior_status,
    })
    return True
