"""ViewModels for CodePeer - state and business logic without Flet imports."""

try:
    # Running from project root (e.g. under pytest): src/ is a package on sys.path
    from src.data.db import connect, create_schema
    from src.data.repository import (
        add_skill,
        get_blocked_ids,
        get_candidates,
        list_assessments,
        save_assessment,
    )
    from src.viewmodels.match_workflow import change_status
except ImportError:
    # Running from src/ (e.g. `python src/main.py`): src/ itself is on sys.path
    from data.db import connect, create_schema
    from data.repository import (
        add_skill,
        get_blocked_ids,
        get_candidates,
        list_assessments,
        save_assessment,
    )
    from viewmodels.match_workflow import change_status


class ViewModelBase:
    """Base class for all ViewModels with common functionality."""

    def __init__(self):
        self._data = {}

    def _get_data(self, key: str) -> object:
        return self._data.get(key)

    def _set_data(self, key: str, value: object) -> None:
        self._data[key] = value


class AssessmentViewModel(ViewModelBase):
    """ViewModel for managing skill assessments and peer matching."""

    MIN_SCORE = 80
    MAX_SUGGESTIONS = 3

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.assessments: dict[int, dict] = {}
        self.users: dict[int, dict] = {}
        self.skills: dict[str, int] = {}
        self.blocked_ids: frozenset[int] = frozenset()

    def create_assessment(self, user_id: int, skill_name: str, score: int) -> int:
        """Create a new assessment score and return its id."""
        conn = connect()
        try:
            create_schema(conn)
            # Find skill id
            skills = get_candidates(conn, skill_name)
            skill_id = None
            for s in skills:
                if s["skill_name"] == skill_name:
                    skill_id = s["user_id"]
                    break
            if skill_id is None:
                skill_id = add_skill(conn, skill_name)

            result = save_assessment(conn, user_id, skill_id, score)
            self._load_all(conn)
            return result
        finally:
            conn.close()

    def _load_all(self, conn=None):
        """Load all data from repository."""
        if conn is None:
            conn = connect()
            own_conn = True
        else:
            own_conn = False

        try:
            create_schema(conn)
            self.blocked_ids = get_blocked_ids(conn)
        finally:
            if own_conn:
                conn.close()

    def get_user_assessments(self, user_id: int) -> list[dict]:
        """Get all assessments for a user."""
        conn = connect()
        try:
            create_schema(conn)
            return list_assessments(conn, user_id)
        finally:
            conn.close()

    def suggest_peers(
        self,
        learner_id: int,
        skill_name: str,
        candidates: list[dict],
        blocked_ids: frozenset[int] | None = None,
    ) -> list[dict]:
        """Suggest up to MAX_SUGGESTIONS peers for a skill, highest score first."""
        blocked_ids = blocked_ids or frozenset()

        eligible = []
        for c in candidates:
            if c["skill_name"] != skill_name:
                continue
            if c["score"] < self.MIN_SCORE:
                continue
            if not c["active"]:
                continue
            if c["user_id"] == learner_id:
                continue
            if c["user_id"] in blocked_ids:
                continue
            eligible.append(c)

        eligible.sort(key=lambda c: (-c["score"], c["user_id"]))
        return eligible[: self.MAX_SUGGESTIONS]

    def get_weakest_skill(self, scores: dict[str, int]) -> str | None:
        """Return the skill name with the lowest score, or None if empty."""
        if not scores:
            return None
        return min(scores, key=scores.get)


class MatchingViewModel(AssessmentViewModel):
    """ViewModel dedicated to peer matching logic."""

    def find_peers(self, learner_id: int, skill_name: str) -> list[dict]:
        """Find peer suggestions for one skill."""
        return self.suggest_peers(learner_id, skill_name, self.blocked_ids)


class WorkflowViewModel(ViewModelBase):
    """ViewModel for match workflow state transitions."""

    def __init__(self) -> None:
        super().__init__()

    def change_status(self, current: str, new: str) -> str:
        """Transition match status, raising ValueError on invalid transitions."""
        return change_status(current, new)


class SkillsViewModel(ViewModelBase):
    """ViewModel for managing skills."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.skills: dict[str, dict] = {}
        self.users: dict[int, dict] = {}

    def get_skills(self) -> list[str]:
        """Get all skill names."""
        conn = connect()
        try:
            create_schema(conn)
            skills = get_candidates(conn, "")
            return list({s["skill_name"] for s in skills})
        finally:
            conn.close()


class UsersViewModel(ViewModelBase):
    """ViewModel for managing users."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.users: dict[int, dict] = {}

    def get_users(self) -> list[dict]:
        """Get all users."""
        conn = connect()
        try:
            create_schema(conn)
            # This would need a proper query - placeholder
            return []
        finally:
            conn.close()
