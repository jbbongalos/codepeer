"""Tests for ViewModels."""

import pytest

from src import viewmodels
from src.viewmodels import AssessmentViewModel, MatchingViewModel, WorkflowViewModel
from src.viewmodels.match_workflow import change_status
from src.viewmodels.matching import suggest_peers, weakest_skill


@pytest.fixture(autouse=True)
def isolate_app_storage(tmp_path, monkeypatch):
    """Avoid reading or writing the developer's real CodePeer data folder."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))


def test_workflow_requested_can_be_accepted():
    assert change_status("Requested", "Accepted") == "Accepted"


def test_workflow_accepted_can_be_completed():
    assert change_status("Accepted", "Completed") == "Completed"


def test_workflow_declined_can_be_undone_to_requested():
    assert change_status("Declined", "Requested") == "Requested"


def test_workflow_invalid_transitions_raise():
    with pytest.raises(ValueError):
        change_status("Requested", "Completed")
    with pytest.raises(ValueError):
        change_status("Accepted", "Declined")
    with pytest.raises(ValueError):
        change_status("Completed", "Requested")


def test_weakest_skill_returns_lowest():
    scores = {"Python loops": 45, "SQL joins": 60, "Git basics": 80}
    assert weakest_skill(scores) == "Python loops"


def test_weakest_skill_returns_none_when_empty():
    assert weakest_skill({}) is None


def peer(user_id: int, score: int, skill: str = "Python", active: bool = True) -> dict:
    return {"user_id": user_id, "skill_name": skill, "score": score, "active": active}


def test_suggest_peers_filters_below_min_score():
    result = suggest_peers(1, "Python", [peer(2, 79)])
    assert result == []


def test_suggest_peers_filters_inactive():
    result = suggest_peers(1, "Python", [peer(2, 90, active=False)])
    assert result == []


def test_suggest_peers_filters_self():
    result = suggest_peers(1, "Python", [peer(1, 95)])
    assert result == []


def test_suggest_peers_filters_blocked():
    result = suggest_peers(1, "Python", [peer(2, 95), peer(3, 90)], blocked_ids=frozenset({2}))
    assert [c["user_id"] for c in result] == [3]


def test_suggest_peers_sorts_highest_first():
    candidates = [peer(2, 85), peer(3, 95), peer(4, 90)]
    result = suggest_peers(1, "Python", candidates)
    assert [c["user_id"] for c in result] == [3, 4, 2]


def test_suggest_peers_limits_to_max():
    candidates = [peer(i, 90) for i in range(2, 8)]
    result = suggest_peers(1, "Python", candidates)
    assert len(result) == 3


def test_suggest_peers_filters_wrong_skill():
    candidates = [peer(2, 90, skill="Python"), peer(3, 95, skill="SQL")]
    result = suggest_peers(1, "Python", candidates)
    assert len(result) == 1
    assert result[0]["skill_name"] == "Python"


def test_assessment_vm_suggest_peers_uses_min_score():
    vm = AssessmentViewModel(page=None)
    # The MIN_SCORE is 80, so peers with 79 should not be suggested
    result = vm.suggest_peers(1, "Python", [peer(2, 79)], frozenset())
    assert result == []


def test_assessment_vm_includes_user_id_in_loaded_assessments(monkeypatch):
    from src.data.db import connect
    from src.data.repository import add_skill, add_user, save_assessment

    conn = connect(":memory:")
    user_id = add_user(conn, "Ana", "ana@example.com", "password-hash")
    skill_id = add_skill(conn, "Python")
    save_assessment(conn, user_id, skill_id, 90)
    monkeypatch.setattr(viewmodels, "connect", lambda: conn)

    from types import SimpleNamespace

    vm = AssessmentViewModel(page=SimpleNamespace(current_user_id=user_id))

    assert next(iter(vm.assessments.values()))["user_id"] == user_id


def test_assessment_vm_suggest_peers_limits_results():
    vm = AssessmentViewModel(page=None)
    candidates = [peer(i, 90) for i in range(2, 8)]
    result = vm.suggest_peers(1, "Python", candidates, frozenset())
    assert len(result) <= vm.MAX_SUGGESTIONS


def test_workflow_vm_change_status_valid():
    vm = WorkflowViewModel()
    assert vm.change_status("Requested", "Accepted") == "Accepted"
    assert vm.change_status("Accepted", "Completed") == "Completed"
    assert vm.change_status("Declined", "Requested") == "Requested"


def test_workflow_vm_change_status_invalid():
    vm = WorkflowViewModel()
    with pytest.raises(ValueError):
        vm.change_status("Requested", "Completed")


def test_matching_vm_find_peers():
    vm = MatchingViewModel(page=None)
    result = vm.find_peers(1, "Python")
    assert len(result) <= vm.MAX_SUGGESTIONS


def test_weakest_skill_in_assessment_vm():
    vm = AssessmentViewModel(page=None)
    assert vm.get_weakest_skill({"Python": 45, "SQL": 60}) == "Python"
    assert vm.get_weakest_skill({}) is None


def _seed_vm_conn(monkeypatch, tmp_path):
    from src.data.db import connect as real_connect
    from src.data.repository import add_skill, add_user, save_assessment

    db_file = str(tmp_path / "test.db")
    conn = real_connect(db_file)
    ana = add_user(conn, "Ana", "ana@example.com", "password-hash")
    ben = add_user(conn, "Ben", "ben@example.com", "password-hash")
    skill_id = add_skill(conn, "Python")
    save_assessment(conn, ana, skill_id, 45)
    save_assessment(conn, ben, skill_id, 90)
    conn.close()
    # Each connect() must yield a fresh connection (ViewModels close theirs).
    monkeypatch.setattr(viewmodels, "connect", lambda: real_connect(db_file))
    return db_file, ana, ben


def test_request_match_persists_and_rejects_duplicate(monkeypatch, tmp_path):
    from src.data.db import connect as real_connect

    db_file, ana, ben = _seed_vm_conn(monkeypatch, tmp_path)
    vm = MatchingViewModel(page=None)

    match_id = vm.request_match(ana, ben, "Python")
    assert match_id is not None and match_id > 0

    from src.data.repository import list_matches

    conn = real_connect(db_file)
    rows = list_matches(conn, ana)
    conn.close()
    assert len(rows) == 1
    assert rows[0]["skill_name"] == "Python"
    assert rows[0]["status"] == "Requested"

    with pytest.raises(ValueError, match="already have an active request"):
        vm.request_match(ana, ben, "Python")


def test_request_match_rejects_self_and_unknown_skill(monkeypatch, tmp_path):
    _db_file, ana, _ben = _seed_vm_conn(monkeypatch, tmp_path)
    vm = MatchingViewModel(page=None)

    with pytest.raises(ValueError, match="cannot request yourself"):
        vm.request_match(ana, ana, "Python")
    with pytest.raises(ValueError, match="Unknown skill"):
        vm.request_match(ana, _ben, "Rust")
