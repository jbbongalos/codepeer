"""GoF State pattern for the match request lifecycle.

The state objects decide which status may follow another status. They do not
make authorization decisions; service-layer RBAC and audit checks remain the
security boundary.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class InvalidStateTransition(ValueError):
    """Raised when a match state does not allow the requested transition."""


class MatchState(ABC):
    """Base class for one match status and its permitted next states."""

    status: str

    @property
    @abstractmethod
    def allowed_next(self) -> tuple[str, ...]:
        """Statuses permitted from this state."""

    @abstractmethod
    def transition_to(self, status: str) -> MatchState:
        """Return the next state or reject a disallowed transition."""

    def _reject(self, status: str) -> None:
        raise InvalidStateTransition(
            f"Invalid change from {self.status!r} to {status!r}"
        )


class RequestedState(MatchState):
    status = "Requested"
    allowed_next = ("Accepted", "Declined")

    def transition_to(self, status: str) -> MatchState:
        if status == "Accepted":
            return AcceptedState()
        if status == "Declined":
            return DeclinedState()
        self._reject(status)


class AcceptedState(MatchState):
    status = "Accepted"
    allowed_next = ("Completed",)

    def transition_to(self, status: str) -> MatchState:
        if status == "Completed":
            return CompletedState()
        self._reject(status)


class DeclinedState(MatchState):
    status = "Declined"
    allowed_next = ("Requested",)

    def transition_to(self, status: str) -> MatchState:
        if status == "Requested":
            return RequestedState()
        self._reject(status)


class CompletedState(MatchState):
    status = "Completed"
    allowed_next = ()

    def transition_to(self, status: str) -> MatchState:
        self._reject(status)


_STATE_TYPES = {
    state.status: state
    for state in (
        RequestedState,
        AcceptedState,
        DeclinedState,
        CompletedState,
    )
}
VALID_STATUSES = tuple(_STATE_TYPES)
VALID_TRANSITIONS = {
    status: set(state_type().allowed_next)
    for status, state_type in _STATE_TYPES.items()
}


class MatchWorkflow:
    """Context that delegates a transition to its current state object."""

    def __init__(self, status: str) -> None:
        try:
            self._state = _STATE_TYPES[status]()
        except (KeyError, TypeError):
            raise InvalidStateTransition(
                f"Invalid change from {status!r}"
            ) from None

    @property
    def status(self) -> str:
        return self._state.status

    def transition_to(self, status: str) -> str:
        self._state = self._state.transition_to(status)
        return self.status


def transition_status(current: str, new: str) -> str:
    """Apply one valid lifecycle transition and return its new status."""
    try:
        workflow = MatchWorkflow(current)
        return workflow.transition_to(new)
    except InvalidStateTransition as exc:
        raise InvalidStateTransition(
            f"Invalid change from {current!r} to {new!r}"
        ) from exc
