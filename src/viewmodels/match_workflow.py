"""Pure match approval workflow transitions.

State transitions:
    Requested -> Accepted | Declined
    Accepted  -> Completed
    Declined  -> Requested (re-open)
    Completed -> (terminal)
"""

try:
    from src.services.match_states import transition_status
except ImportError:  # Running with src/ itself on sys.path
    from services.match_states import transition_status


def change_status(current: str, new: str) -> str:
    """Transition match status, raising ValueError on invalid transitions."""
    return transition_status(current, new)
