"""Focused behavior checks for the GoF pattern implementations."""

import pytest

from src.services import auth_service, match_commands
from src.services.match_commands import ChangeMatchStatusCommand
from src.services.match_states import (
    AcceptedState,
    CompletedState,
    DeclinedState,
    InvalidStateTransition,
    MatchWorkflow,
    RequestedState,
)


@pytest.mark.parametrize(
    ("state", "next_status", "expected"),
    [
        (RequestedState(), "Accepted", AcceptedState),
        (RequestedState(), "Declined", DeclinedState),
        (AcceptedState(), "Completed", CompletedState),
        (DeclinedState(), "Requested", RequestedState),
    ],
)
def test_state_pattern_allows_defined_transitions(state, next_status, expected):
    assert isinstance(state.transition_to(next_status), expected)


def test_state_pattern_rejects_terminal_transition():
    with pytest.raises(InvalidStateTransition):
        MatchWorkflow("Completed").transition_to("Requested")


def test_student_factory_always_uses_student_role(monkeypatch):
    monkeypatch.setattr(auth_service, "_create_account", lambda *a, **kw: kw)
    result = auth_service.StudentAccountCreator().create(
        object(), "A Student", "student@example.com", "Password-123!"
    )
    assert result["role"] == "student"


def test_first_admin_factory_rejects_nonempty_database(monkeypatch):
    monkeypatch.setattr(auth_service, "has_registered_users", lambda _conn: True)
    with pytest.raises(auth_service.RegistrationError, match="already been created"):
        auth_service.FirstAdminAccountCreator().create(
            object(), "Admin", "admin@example.com", "Password-123!"
        )


def test_status_command_executes_through_service_and_can_undo(monkeypatch):
    calls = []
    monkeypatch.setattr(
        match_commands.repository,
        "get_match",
        lambda _conn, _mid: {"status": "Requested"},
    )
    monkeypatch.setattr(
        match_commands.db_match_service,
        "change_status",
        lambda *args: calls.append(("execute", args[1:])),
    )
    monkeypatch.setattr(
        match_commands.db_match_service,
        "undo_status",
        lambda *args: calls.append(("undo", args[1:])),
    )

    command = ChangeMatchStatusCommand(7, "Accepted", 12)
    assert command.execute(object()) is True
    assert command.prior_status == "Requested"
    assert command.undo(object()) is True
    assert [name for name, _ in calls] == ["execute", "undo"]
    with pytest.raises(RuntimeError, match="cannot be undone"):
        command.undo(object())

