"""Tests for the State Option match approval workflow (services/match_service.py)."""

import pytest

from src.services.match_service import (
    InvalidTransition,
    MatchService,
    SeparationOfDutiesError,
)


def test_create_request_returns_requested():
    svc = MatchService()
    m = svc.create_request(learner_id=1, helper_id=2, skill_id=10)
    assert m.status == "Requested"
    assert m.learner_id == 1
    assert m.helper_id == 2


def test_cannot_request_self():
    svc = MatchService()
    with pytest.raises(SeparationOfDutiesError):
        svc.create_request(learner_id=1, helper_id=1, skill_id=10)


def test_helper_can_accept():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    svc.change_status(m.id, "Accepted", actor_id=2)
    assert svc.get(m.id).status == "Accepted"


def test_requester_cannot_accept_own_request():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    with pytest.raises(SeparationOfDutiesError):
        svc.change_status(m.id, "Accepted", actor_id=1)


def test_accepted_can_be_completed():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    svc.change_status(m.id, "Accepted", actor_id=2)
    svc.change_status(m.id, "Completed", actor_id=2)
    assert svc.get(m.id).status == "Completed"


def test_completed_is_terminal():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    svc.change_status(m.id, "Accepted", actor_id=2)
    svc.change_status(m.id, "Completed", actor_id=2)
    with pytest.raises(InvalidTransition):
        svc.change_status(m.id, "Requested", actor_id=2)


def test_declined_can_be_reopened():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    svc.change_status(m.id, "Declined", actor_id=2)
    svc.change_status(m.id, "Requested", actor_id=1)
    assert svc.get(m.id).status == "Requested"


def test_invalid_transition_raises():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    with pytest.raises(InvalidTransition):
        svc.change_status(m.id, "Completed", actor_id=2)


def test_unknown_status_raises():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    with pytest.raises(InvalidTransition):
        svc.change_status(m.id, "Bogus", actor_id=2)


def test_undo_restores_previous_status():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    svc.change_status(m.id, "Accepted", actor_id=2)
    assert svc.get(m.id).status == "Accepted"
    restored = svc.undo()
    assert restored is not None
    assert svc.get(m.id).status == "Requested"


def test_undo_empty_returns_none():
    svc = MatchService()
    assert svc.undo() is None


def test_can_undo_flag():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    assert not svc.can_undo()
    svc.change_status(m.id, "Declined", actor_id=2)
    assert svc.can_undo()


def test_list_for_user():
    svc = MatchService()
    svc.create_request(1, 2, 10)
    svc.create_request(3, 2, 10)
    assert len(svc.list_for_user(2)) == 2
    assert len(svc.list_for_user(1)) == 1


def test_to_dict():
    svc = MatchService()
    m = svc.create_request(1, 2, 10)
    d = svc.to_dict(m)
    assert d["status"] == "Requested"
    assert d["id"] == m.id
    assert isinstance(d["history"], list)


def test_get_missing_raises_keyerror():
    svc = MatchService()
    with pytest.raises(KeyError):
        svc.get(999)
