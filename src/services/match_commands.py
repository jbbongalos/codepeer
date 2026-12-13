"""Command objects for permission-checked match status operations."""

from dataclasses import dataclass

if __package__ == "src.services":
    from src.data import repository
    from src.services import db_match_service
else:  # Running with src/ itself on sys.path
    from data import repository
    from services import db_match_service


@dataclass
class ChangeMatchStatusCommand:
    """Execute and undo one match status change through the service layer."""

    match_id: int
    new_status: str
    actor_id: int
    prior_status: str | None = None
    _executed: bool = False
    _undone: bool = False

    def execute(self, conn) -> bool:
        if self._executed:
            raise RuntimeError("This status-change command was already executed.")
        match = repository.get_match(conn, self.match_id)
        if match is None:
            raise KeyError(f"Match {self.match_id} not found")
        db_match_service.change_status(
            conn, self.match_id, self.new_status, self.actor_id
        )
        self.prior_status = match["status"]
        self._executed = True
        return True

    def undo(self, conn) -> bool:
        if not self._executed or self._undone or self.prior_status is None:
            raise RuntimeError("This status-change command cannot be undone.")
        db_match_service.undo_status(
            conn, self.match_id, self.prior_status, self.actor_id
        )
        self._undone = True
        return True
