"""Tests for assessment score text parsing and range enforcement."""

import pytest

from src.services.validation import assessment_score_text


@pytest.mark.parametrize(("raw", "expected"), [("0", 0), ("65", 65), ("100", 100), (" 42 ", 42)])
def test_assessment_score_text_accepts_integer_boundaries(raw, expected):
    assert assessment_score_text(raw) == expected


@pytest.mark.parametrize("raw", ["", "abc", "80.5", "-1", "101"])
def test_assessment_score_text_rejects_invalid_values(raw):
    with pytest.raises((TypeError, ValueError)):
        assessment_score_text(raw)
