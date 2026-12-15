from types import SimpleNamespace

from src.viewmodels import AssessmentViewModel
from src.viewmodels.shared_state import (
    SharedAppState,
    observe_shared_data,
    refresh_cached_view,
    shared_state_for,
)


def test_shared_state_notifies_three_observing_views():
    state = SharedAppState()
    received = {}

    for view_id in ("dashboard", "skills", "assessments"):
        state.subscribe(
            view_id,
            lambda event, current=view_id: received.__setitem__(current, event),
        )

    state.publish("assessments_changed")

    assert state.observer_count == 3
    assert received == {
        "dashboard": "assessments_changed",
        "skills": "assessments_changed",
        "assessments": "assessments_changed",
    }


def test_shared_state_replaces_duplicate_view_subscription():
    state = SharedAppState()
    calls = []
    state.subscribe("dashboard", lambda _event: calls.append("old"))
    state.subscribe("dashboard", lambda _event: calls.append("new"))

    state.publish("skills_changed")

    assert state.observer_count == 1
    assert calls == ["new"]


def test_shared_state_is_created_once_per_page():
    page = SimpleNamespace()

    first = shared_state_for(page)
    second = shared_state_for(page)

    assert first is second


def test_refresh_cached_view_rebuilds_visible_view():
    calls = []
    page = SimpleNamespace(
        _codepeer_view_indexes={"skills": 4},
        _codepeer_view_cache={4: "old controls"},
        _codepeer_current_view=4,
        switch_view=calls.append,
    )

    refresh_cached_view(page, "skills", "assessments_changed")

    assert 4 not in page._codepeer_view_cache
    assert calls == [4]


def test_refresh_cached_view_invalidates_hidden_view_without_switching():
    calls = []
    page = SimpleNamespace(
        _codepeer_view_indexes={"skills": 4},
        _codepeer_view_cache={4: "old controls"},
        _codepeer_current_view=2,
        switch_view=calls.append,
    )

    refresh_cached_view(page, "skills", "assessments_changed")

    assert 4 not in page._codepeer_view_cache
    assert calls == []


def test_refresh_cached_view_does_nothing_for_unknown_view():
    page = SimpleNamespace(
        _codepeer_view_indexes={},
        _codepeer_view_cache={4: "existing controls"},
        _codepeer_current_view=4,
    )

    refresh_cached_view(page, "missing", "assessments_changed")

    assert page._codepeer_view_cache == {4: "existing controls"}


def test_refresh_visible_view_invalidates_without_switch_callback():
    page = SimpleNamespace(
        _codepeer_view_indexes={"skills": 4},
        _codepeer_view_cache={4: "old controls"},
        _codepeer_current_view=4,
        switch_view=None,
    )

    refresh_cached_view(page, "skills", "skills_changed")

    assert 4 not in page._codepeer_view_cache


def test_observer_ignores_unrelated_events():
    calls = []
    page = SimpleNamespace(
        _codepeer_view_indexes={"dashboard": 1},
        _codepeer_view_cache={1: "dashboard controls"},
        _codepeer_current_view=1,
        switch_view=calls.append,
    )

    observe_shared_data(page, "dashboard")
    shared_state_for(page).publish("unrelated_event")

    assert page._codepeer_view_cache == {1: "dashboard controls"}
    assert calls == []


def test_observer_refreshes_after_a_shared_data_event():
    calls = []
    page = SimpleNamespace(
        _codepeer_view_indexes={"skills": 4},
        _codepeer_view_cache={4: "old controls"},
        _codepeer_current_view=4,
        switch_view=calls.append,
    )

    observe_shared_data(page, "skills")
    shared_state_for(page).publish("skills_changed")

    assert 4 not in page._codepeer_view_cache
    assert calls == [4]


def test_user_changes_refresh_observing_views():
    calls = []
    page = SimpleNamespace(
        _codepeer_view_indexes={"dashboard": 0},
        _codepeer_view_cache={0: "old controls"},
        _codepeer_current_view=0,
        switch_view=calls.append,
    )

    observe_shared_data(page, "dashboard")
    shared_state_for(page).publish("users_changed")

    assert 0 not in page._codepeer_view_cache
    assert calls == [0]


def test_assessment_viewmodel_derives_current_user_state():
    vm = AssessmentViewModel.__new__(AssessmentViewModel)
    vm.page = SimpleNamespace(current_user_id=7)
    vm.assessments = {
        1: {"user_id": 7, "skill_name": "Python", "score": 40},
        2: {"user_id": 7, "skill_name": "Python", "score": 60},
        3: {"user_id": 7, "skill_name": "SQL", "score": 80},
        4: {"user_id": 8, "skill_name": "Python", "score": 1},
    }

    assert vm.assessment_count == 3
    assert vm.average_score == 60
    assert vm.skill_scores == {"Python": 50, "SQL": 80}
    assert vm.weakest_skill == "Python"
    assert [item["score"] for item in vm.my_assessments] == [40, 60, 80]
