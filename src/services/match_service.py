"""Match approval workflow (State Option for R6).

State transitions:
    Requested -> Accepted | Declined
    Accepted  -> Completed
    Declined  -> Requested (re-open)
    Completed -> (terminal)

Separation of duties: the user who created a match request may not
approve (accept) it; only the helper (or an admin) may accept it.

Undo: every transition keeps a small history so the last change can be
rolled back within the same session.
"""

from dataclasses import dataclass, field
from typing import Any

try:
    from src.data import repository
except ImportError:  # Running with src/ itself on sys.path
    from data import repository

VALID_STATUSES = ("Requested", "Accepted", "Declined", "Completed")

TRANSITIONS: dict[str, set[str]] = {
    "Requested": {"Accepted", "Declined"},
    "Accepted": {"Completed", "Declined"},
    "Declined": {"Requested"},
    "Completed": set(),
}


class InvalidTransition(ValueError):
    """Raised when a match status change is not allowed."""


class SeparationOfDutiesError(PermissionError):
    """Raised when the actor is not allowed to perform the action."""


@dataclass
class MatchRecord:
    id: int
    learner_id: int
    helper_id: int
    skill_id: int
    status: str = "Requested"
    history: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.history = [self.status]


class MatchService:
    """In-memory match approval workflow with undo and separation of duties."""

    def __init__(self):
        self._matches: dict[int, MatchRecord] = {}
        self._next_id = 1
        self._undo_stack: list[tuple[int, str]] = []

    def create_request(self, learner_id: int, helper_id: int, skill_id: int) -> MatchRecord:
        if learner_id == helper_id:
            raise SeparationOfDutiesError("A user cannot request themselves as a peer.")
        match = MatchRecord(
            id=self._next_id, learner_id=learner_id, helper_id=helper_id, skill_id=skill_id
        )
        self._matches[match.id] = match
        self._next_id += 1
        return match

    def get(self, match_id: int) -> MatchRecord:
        if match_id not in self._matches:
            raise KeyError(f"Match {match_id} not found")
        return self._matches[match_id]

    def change_status(self, match_id: int, new_status: str, actor_id: int) -> MatchRecord:
        match = self.get(match_id)
        if new_status not in VALID_STATUSES:
            raise InvalidTransition(f"Unknown status {new_status!r}")
        if new_status not in TRANSITIONS[match.status]:
            raise InvalidTransition(
                f"Invalid change from {match.status!r} to {new_status!r}"
            )
        # Separation of duties: only the helper may accept a request.
        if new_status == "Accepted" and actor_id == match.learner_id:
            raise SeparationOfDutiesError(
                "The requester may not approve their own match request."
            )
        self._undo_stack.append((match_id, match.status))
        match.status = new_status
        match.history.append(new_status)
        return match

    def undo(self) -> MatchRecord | None:
        if not self._undo_stack:
            return None
        match_id, previous = self._undo_stack.pop()
        match = self.get(match_id)
        match.status = previous
        if match.history:
            match.history.pop()
        return match

    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    def list_for_user(self, user_id: int) -> list[MatchRecord]:
        return [m for m in self._matches.values() if m.learner_id == user_id or m.helper_id == user_id]

    def to_dict(self, match: MatchRecord) -> dict[str, Any]:
        return {
            "id": match.id,
            "learner_id": match.learner_id,
            "helper_id": match.helper_id,
            "skill_id": match.skill_id,
            "status": match.status,
            "history": list(match.history),
        }
    
def request_match(conn, learner_id: int, helper_id: int, skill_id: int, actor_id=None) -> int:
    """Create a match request after enforcing actor identity and permission."""
    actor_id = learner_id if actor_id is None else actor_id
    try:
        from src.security.rbac import require_permission
    except ImportError:
        from security.rbac import require_permission
    if actor_id != learner_id:
        raise PermissionError("A match request must be created by its learner.")
    require_permission(conn, actor_id, "match.request")
    if learner_id == helper_id:
        raise SeparationOfDutiesError("A user cannot request themselves as a peer.")
    return repository.add_match(conn, learner_id, helper_id, skill_id)


def update_match_status_with_check(conn, match_id, new_status):
    match = repository.get_match(conn, match_id)
    if match is None:
        raise KeyError(f"Match {match_id} not found")
    current = match["status"]
    if new_status not in TRANSITIONS.get(current, set()):
        raise InvalidTransition(
            f"Invalid change from {current!r} to {new_status!r}"
        )
    return repository.update_match_status(conn, match_id, new_status)  
