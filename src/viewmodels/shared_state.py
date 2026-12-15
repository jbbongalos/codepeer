"""Small observable app-wide state store used by the Flet views."""

from collections.abc import Callable

SHARED_DATA_EVENTS = frozenset(
    {"assessments_changed", "skills_changed", "users_changed"}
)


class SharedAppState:
    """Notify registered views when shared, persisted data changes."""

    def __init__(self) -> None:
        self._observers: dict[str, Callable[[str], None]] = {}

    def subscribe(self, view_id: str, observer: Callable[[str], None]) -> None:
        """Register or replace one view's change callback."""
        self._observers[view_id] = observer

    def publish(self, event: str) -> None:
        """Notify every registered view about a persisted data change."""
        for observer in tuple(self._observers.values()):
            observer(event)

    @property
    def observer_count(self) -> int:
        """Number of distinct views currently observing shared state."""
        return len(self._observers)


def shared_state_for(page) -> SharedAppState:
    """Return the current app session's single shared state store."""
    state = getattr(page, "_codepeer_shared_state", None)
    if state is None:
        state = SharedAppState()
        page._codepeer_shared_state = state
    return state


def refresh_cached_view(page, view_id: str, event: str) -> None:
    """Invalidate a cached view and immediately rebuild it when visible."""
    view_indexes = getattr(page, "_codepeer_view_indexes", {})
    view_cache = getattr(page, "_codepeer_view_cache", {})
    index = view_indexes.get(view_id)
    if index is None:
        return
    view_cache.pop(index, None)
    if getattr(page, "_codepeer_current_view", None) == index:
        switch_view = getattr(page, "switch_view", None)
        if callable(switch_view):
            switch_view(index)


def observe_shared_data(page, view_id: str) -> None:
    """Make a data view redraw after assessment, skill, or user changes."""
    def refresh(event: str) -> None:
        if event in SHARED_DATA_EVENTS:
            refresh_cached_view(page, view_id, event)

    shared_state_for(page).subscribe(view_id, refresh)
