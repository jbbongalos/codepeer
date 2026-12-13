"""Matching rule for CodePeer. Pure Python, no Flet imports."""

MIN_SCORE = 80
MAX_SUGGESTIONS = 3


def weakest_skill(scores):
    """Return the skill name with the lowest score, or None if there are no scores."""
    if not scores:
        return None
    return min(scores, key=scores.get)


def suggest_peers(learner_id, skill, candidates, blocked_ids=frozenset()):
    """Return up to 3 eligible peers for one skill, highest score first."""
    eligible = []
    for c in candidates:
        if c["skill_name"].lower() != skill.lower():
            continue
        if c["score"] < MIN_SCORE:
            continue
        if not c["active"]:
            continue
        if c["user_id"] == learner_id:
            continue
        if c["user_id"] in blocked_ids:
            continue
        eligible.append(c)

    # Highest score first. If scores are equal, the lower user_id comes first.
    eligible.sort(key=lambda c: (-c["score"], c["user_id"]))
    return eligible[:MAX_SUGGESTIONS]
