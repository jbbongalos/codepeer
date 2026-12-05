import pytest

from src.viewmodels.match_workflow import change_status


def test_requested_can_be_accepted():
    assert change_status("Requested", "Accepted") == "Accepted"

def test_accepted_can_be_completed():
    assert change_status("Accepted", "Completed") == "Completed"

def test_declined_can_be_undone_to_requested():
    assert change_status("Declined", "Requested") == "Requested"

def test_requested_cannot_jump_to_completed():
    with pytest.raises(ValueError):
        change_status("Requested", "Completed")
