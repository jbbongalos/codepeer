"""ViewModels for CodePeer - state and business logic without Flet imports."""

try:
    # Running from project root (e.g. under pytest): src/ is a package on sys.path
    from src.data.db import connect, create_schema
    from src.data.repository import (
        add_skill,
        get_blocked_ids,
        get_candidates,
        get_skill_id,
        list_assessments,
        list_matches,
        list_skills,
        list_users,
    )
    from src.services.match_service import (
        request_match as _service_request_match,
    )
    from src.viewmodels.match_workflow import change_status
except ImportError:
    # Running with src/ itself on sys.path (packaged Flet app):
    from data.db import connect, create_schema
    from data.repository import (
        add_skill,
        get_blocked_ids,
        get_candidates,
        get_skill_id,
        list_assessments,
        list_matches,
        list_skills,
        list_users,
    )
    from services.match_service import (
        request_match as _service_request_match,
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
        self._load_all()

    def create_assessment(self, user_id: int, skill_name: str, score: int) -> int:
        """Create a new assessment score and return its id."""
        conn = connect()
        try:
            create_schema(conn)
            skill_id = get_skill_id(conn, skill_name)
            if skill_id is None:
                skill_id = add_skill(conn, skill_name)

            from src.services.admin_service import create_assessment
            actor_id = getattr(self.page, "current_user_id", None)
            result = create_assessment(conn, actor_id, user_id, skill_id, score)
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
            # Load users
            self.users = {u["id"]: u for u in list_users(conn)}
            # Load skills
            self.skills = {name: None for name in list_skills(conn)}
            # Load assessments
            self.assessments = {}
            for u_id in self.users:
                for a in list_assessments(conn, u_id):
                    self.assessments[a["id"]] = {**a, "user_id": u_id}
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

    def find_peers(self, learner_id: int, skill_name: str, blocked_ids=None) -> list[dict]:
        """Find peer suggestions for one skill."""
        conn = connect()
        try:
            create_schema(conn)
            candidates = get_candidates(conn, skill_name)
            # enrich candidates with display_name
            users = {u["id"]: u for u in list_users(conn)}
            for c in candidates:
                u = users.get(c["user_id"], {})
                c["display_name"] = u.get("display_name", f"User {c['user_id']}")
            blocked = blocked_ids if blocked_ids is not None else self.blocked_ids
            if not blocked:
                blocked = get_blocked_ids(conn)
            self.blocked_ids = blocked
        finally:
            conn.close()
        return self.suggest_peers(learner_id, skill_name, candidates, blocked)

    def request_match(self, learner_id: int, helper_id: int, skill_name: str) -> int:
        """Persist a match request via the match service.

        Raises ValueError for a self-request, an unknown skill, or when an
        active (Requested/Accepted) request for the same peer+skill
        already exists. Returns the new match id.
        """
        if learner_id == helper_id:
            raise ValueError("You cannot request yourself as a peer.")
        conn = connect()
        try:
            create_schema(conn)
            skill_id = get_skill_id(conn, skill_name)
            if skill_id is None:
                raise ValueError(f"Unknown skill: {skill_name!r}")
            for existing in list_matches(conn, learner_id):
                if (
                    existing["helper_id"] == helper_id
                    and existing.get("skill_name") == skill_name
                    and existing["status"] in ("Requested", "Accepted")
                ):
                    raise ValueError(
                        "You already have an active request with this peer "
                        f"for {skill_name}."
                    )
            return _service_request_match(
                conn, learner_id, helper_id, skill_id
            )
        finally:
            conn.close()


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
        conn = connect()
        try:
            create_schema(conn)
            self.skills = {name: None for name in list_skills(conn)}
        finally:
            conn.close()

    def get_skills(self) -> list[str]:
        """Get all skill names."""
        conn = connect()
        try:
            create_schema(conn)
            return list_skills(conn)
        finally:
            conn.close()


class UsersViewModel(ViewModelBase):
    """ViewModel for managing users."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.users: dict[int, dict] = {}
        conn = connect()
        try:
            create_schema(conn)
            self.users = {u["id"]: u for u in list_users(conn)}
        finally:
            conn.close()

    def get_users(self) -> list[dict]:
        """Get all users."""
        conn = connect()
        try:
            create_schema(conn)
            return list_users(conn)
        finally:
            conn.close()
