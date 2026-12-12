"""Pure match approval workflow transitions (State Option ST2).

State transitions:
    Requested -> Accepted | Declined
    Accepted  -> Completed | Declined
    Declined  -> Requested (re-open)
    Completed -> (terminal)
"""

VALID_TRANSITIONS = {
    "Requested": {"Accepted", "Declined"},
    "Accepted": {"Completed", "Declined"},
    "Declined": {"Requested"},
    "Completed": set(),
}


def change_status(current: str, new: str) -> str:
    """Transition match status, raising ValueError on invalid transitions."""
    if new not in VALID_TRANSITIONS.get(current, set()):
        raise ValueError(f"Invalid change from {current!r} to {new!r}")
    return new
