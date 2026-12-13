from src.viewmodels.matching import suggest_peers, weakest_skill


def peer(user_id, score, skill="Python loops", active=True):
    """Make one fake candidate row, the same shape as the database returns."""
    return {
        "user_id": user_id,
        "skill_name": skill,
        "score": score,
        "active": active,
    }


def test_weakest_skill_is_the_lowest_score():
    scores = {"Python loops": 45, "SQL joins": 60}
    assert weakest_skill(scores) == "Python loops"


def test_weakest_skill_is_none_when_no_scores():
    assert weakest_skill({}) is None


def test_peer_with_79_is_not_suggested():
    result = suggest_peers(1, "Python loops", [peer(2, 79)])
    assert result == []


def test_no_candidates_returns_empty_list():
    assert suggest_peers(1, "Python loops", []) == []


def test_inactive_peer_is_not_suggested():
    result = suggest_peers(1, "Python loops", [peer(2, 95, active=False)])
    assert result == []


def test_learner_is_never_their_own_peer():
    result = suggest_peers(1, "Python loops", [peer(1, 95)])
    assert result == []


def test_higher_score_comes_first():
    candidates = [peer(2, 85), peer(3, 95), peer(4, 90)]
    result = suggest_peers(1, "Python loops", candidates)
    assert [c["user_id"] for c in result] == [3, 4, 2]


def test_at_most_three_peers_are_returned():
    candidates = [peer(i, 90) for i in range(2, 8)]
    result = suggest_peers(1, "Python loops", candidates)
    assert len(result) == 3


def test_blocked_peer_is_not_suggested():
    candidates = [peer(2, 95), peer(3, 90)]
    result = suggest_peers(1, "Python loops", candidates, blocked_ids=frozenset({2}))
    assert [c["user_id"] for c in result] == [3]


def test_skill_matching_is_case_insensitive():
    candidates = [peer(2, 95, skill="Python loops")]
    assert suggest_peers(1, "python loops", candidates)
    assert suggest_peers(1, "PYTHON LOOPS", candidates)
