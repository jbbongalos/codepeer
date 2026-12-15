"""ViewModels for CodePeer - state and business logic without Flet imports."""

try:
    # Running from project root (e.g. under pytest): src/ is a package on sys.path
    from src.data.db import connect, create_schema
    from src.data.repository import get_skill_id
    from src.security.rbac import PermissionDeniedError
    from src.services.db_match_service import list_matches_for_actor
    from src.services.match_service import (
        request_match as _service_request_match,
    )
    from src.services.read_service import (
        find_candidates,
        get_blocked_ids_for_actor,
        list_assessments_for_actor,
        list_skills_for_actor,
        list_users_for_actor,
        load_assessments_overview,
    )
    from src.viewmodels.match_workflow import change_status
except ImportError:
    # Running with src/ itself on sys.path (packaged Flet app):
    from data.db import connect, create_schema
    from data.repository import get_skill_id
    from security.rbac import PermissionDeniedError
    from services.db_match_service import list_matches_for_actor
    from services.match_service import (
        request_match as _service_request_match,
    )
    from services.read_service import (
        find_candidates,
        get_blocked_ids_for_actor,
        list_assessments_for_actor,
        list_skills_for_actor,
        list_users_for_actor,
        load_assessments_overview,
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
            actor_id = getattr(self.page, "current_user_id", None)
            if skill_id is None:
                # New skills are created only through the gated service
                # (skill.create); other actors get the unknown-skill error.
                try:
                    from src.services.admin_service import add_skill
                except ImportError:
                    from services.admin_service import add_skill
                try:
                    skill_id = add_skill(conn, actor_id, skill_name)
                except PermissionDeniedError:
                    raise ValueError(
                        f"Unknown skill: {skill_name!r}"
                    ) from None

            try:
                from src.services.admin_service import create_assessment
            except ImportError:
                from services.admin_service import create_assessment
            result = create_assessment(conn, actor_id, user_id, skill_id, score)
            self._load_all(conn)
            return result
        finally:
            conn.close()

    def _actor_id(self):
        """Signed-in actor from the page, or None when there is no session."""
        if self.page is None:
            return None
        return getattr(self.page, "current_user_id", None)

    def _load_all(self, conn=None):
        """Load display data through the gated read service.

        Fails closed (empty state) when the actor has no session or lacks
        the permissions for these reads.
        """
        if conn is None:
            conn = connect()
            own_conn = True
        else:
            own_conn = False

        try:
            create_schema(conn)
            actor_id = self._actor_id()
            try:
                self.blocked_ids = get_blocked_ids_for_actor(conn, actor_id)
                self.users = {
                    u["id"]: u for u in list_users_for_actor(conn, actor_id)
                }
                self.skills = {
                    name: None
                    for name in list_skills_for_actor(conn, actor_id)
                }
                self.assessments = {
                    a["id"]: a
                    for a in load_assessments_overview(conn, actor_id)
                }
            except PermissionDeniedError:
                self.blocked_ids = frozenset()
                self.users = {}
                self.skills = {}
                self.assessments = {}
        finally:
            if own_conn:
                conn.close()

    @property
    def my_assessments(self) -> tuple[dict, ...]:
        """Current user's assessments, sorted from weakest upward."""
        actor_id = self._actor_id()
        assessments = [
            item
            for item in self.assessments.values()
            if item.get("user_id") == actor_id
        ]
        return tuple(
            sorted(
                assessments,
                key=lambda item: (
                    item.get("score", 0),
                    item.get("skill_name", "").casefold(),
                ),
            )
        )

    @property
    def assessment_count(self) -> int:
        """Number of assessment records for the current user."""
        return len(self.my_assessments)

    @property
    def skill_scores(self) -> dict[str, float]:
        """Average score by skill, derived from current assessment records."""
        scores: dict[str, list[int]] = {}
        for item in self.my_assessments:
            name = item.get("skill_name")
            score = item.get("score")
            if isinstance(name, str) and isinstance(score, (int, float)):
                scores.setdefault(name, []).append(score)
        return {
            name: sum(values) / len(values)
            for name, values in scores.items()
            if values
        }

    @property
    def weakest_skill(self) -> str | None:
        """Name of the skill with the lowest derived average score."""
        scores = self.skill_scores
        if not scores:
            return None
        return min(scores, key=lambda name: (scores[name], name.casefold()))

    @property
    def average_score(self) -> float:
        """Average score across this user's assessments, computed on demand."""
        assessments = self.my_assessments
        if not assessments:
            return 0.0
        return sum(item["score"] for item in assessments) / len(assessments)

    def get_user_assessments(self, user_id: int) -> list[dict]:
        """Get all assessments for a user (own records, or view_all)."""
        conn = connect()
        try:
            create_schema(conn)
            try:
                return list_assessments_for_actor(
                    conn, self._actor_id(), user_id
                )
            except PermissionDeniedError:
                return []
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
            if c["skill_name"].lower() != skill_name.lower():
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
            try:
                candidates = find_candidates(conn, learner_id, skill_name)
                # enrich candidates with display_name
                users = {
                    u["id"]: u
                    for u in list_users_for_actor(conn, learner_id)
                }
            except PermissionDeniedError:
                return []
            for c in candidates:
                u = users.get(c["user_id"], {})
                c["display_name"] = u.get("display_name", f"User {c['user_id']}")
            blocked = blocked_ids if blocked_ids is not None else self.blocked_ids
            if not blocked:
                try:
                    blocked = get_blocked_ids_for_actor(conn, learner_id)
                except PermissionDeniedError:
                    blocked = frozenset()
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
            for existing in list_matches_for_actor(conn, learner_id, learner_id):
                if (
                    existing["helper_id"] == helper_id
                    and existing.get("skill_name", "").lower() == skill_name.lower()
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
            try:
                names = list_skills_for_actor(
                    conn, getattr(page, "current_user_id", None)
                )
            except PermissionDeniedError:
                names = []
            self.skills = {name: None for name in names}
        finally:
            conn.close()

    def get_skills(self) -> list[str]:
        """Get all skill names visible to the signed-in actor."""
        conn = connect()
        try:
            create_schema(conn)
            try:
                return list_skills_for_actor(
                    conn, getattr(self.page, "current_user_id", None)
                )
            except PermissionDeniedError:
                return []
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
            try:
                users = list_users_for_actor(
                    conn, getattr(page, "current_user_id", None)
                )
            except PermissionDeniedError:
                users = []
            self.users = {u["id"]: u for u in users}
        finally:
            conn.close()

    def get_users(self) -> list[dict]:
        """Get sanitized users visible to the signed-in actor."""
        conn = connect()
        try:
            create_schema(conn)
            try:
                return list_users_for_actor(
                    conn, getattr(self.page, "current_user_id", None)
                )
            except PermissionDeniedError:
                return []
        finally:
            conn.close()
