"""Reusable validation for values accepted by application services."""

import re

_EMAIL_LOCAL_RE = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+\Z")
_EMAIL_DOMAIN_LABEL_RE = re.compile(
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z"
)
VALID_ROLES = frozenset({"student", "helper", "admin", "auditor"})


def display_name(value: str) -> str:
    """Return a normalized display name or raise ``ValueError``."""
    if not isinstance(value, str):
        raise TypeError("Display name must be text.")
    value = value.strip()
    if not value:
        raise ValueError("Please enter your display name.")
    if len(value) > 80:
        raise ValueError("Display name must be 80 characters or fewer.")
    if any(ord(char) < 32 for char in value):
        raise ValueError("Display name cannot contain control characters.")
    return value


def email_address(value: str) -> str:
    """Return a normalized email address with common ASCII syntax."""
    if not isinstance(value, str):
        raise TypeError("Please enter a valid email address.")
    address = value.strip().lower()
    if len(address) > 254 or address.count("@") != 1:
        raise ValueError("Please enter a valid email address.")

    local, domain = address.split("@")
    if (
        not local
        or len(local) > 64
        or local.startswith(".")
        or local.endswith(".")
        or ".." in local
        or not _EMAIL_LOCAL_RE.fullmatch(local)
        or len(domain) > 253
    ):
        raise ValueError("Please enter a valid email address.")

    labels = domain.split(".")
    if len(labels) < 2 or len(labels[-1]) < 2 or not labels[-1].isalpha():
        raise ValueError("Please enter a valid email address.")
    if not all(
        len(label) <= 63 and _EMAIL_DOMAIN_LABEL_RE.fullmatch(label)
        for label in labels
    ):
        raise ValueError("Please enter a valid email address.")
    return address


def skill_name(value: str) -> str:
    """Return a normalized skill name or reject blank/oversized values."""
    if not isinstance(value, str):
        raise TypeError("Skill name must be text.")
    value = value.strip()
    if not value:
        raise ValueError("Please enter a skill name.")
    if len(value) > 80:
        raise ValueError("Skill name must be 80 characters or fewer.")
    if any(ord(char) < 32 for char in value):
        raise ValueError("Skill name cannot contain control characters.")
    return value


def report_reason(value: str) -> str:
    """Return a trimmed report reason within the supported length."""
    if not isinstance(value, str):
        raise TypeError("Please provide a reason.")
    value = value.strip()
    if not value:
        raise ValueError("Please provide a reason.")
    if len(value) > 1000:
        raise ValueError("Report reason must be 1000 characters or fewer.")
    return value


def positive_id(value: int, field: str = "ID") -> int:
    """Require a positive integer identifier; booleans are not IDs."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field} must be a positive whole number.")
    return value


def score_value(value: int) -> int:
    """Require an integer assessment score from 0 through 100."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("Score must be a whole number between 0 and 100.")
    if not 0 <= value <= 100:
        raise ValueError("Score must be between 0 and 100.")
    return value


def assessment_score_text(value: str) -> int:
    """Parse and validate the score text entered in the assessment form."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Score must be a number between 0 and 100.")
    try:
        score = int(value.strip())
    except ValueError:
        raise ValueError("Score must be a number between 0 and 100.") from None
    return score_value(score)


def user_role(value: str) -> str:
    """Require one of the application roles."""
    if not isinstance(value, str) or value not in VALID_ROLES:
        raise ValueError("Please select a valid user role.")
    return value


def boolean_value(value: bool, field: str = "Value") -> bool:
    """Require an actual boolean rather than truthy/falsy values."""
    if not isinstance(value, bool):
        raise TypeError(f"{field} must be true or false.")
    return value
