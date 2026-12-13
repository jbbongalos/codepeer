"""Regression tests for backend account registration validation."""

import pytest

from src.data.db import connect
from src.security.crypto import load_keys
from src.services.auth_service import RegistrationError, register_user


@pytest.fixture
def registration_db(tmp_path, monkeypatch):
    """Initialize key material before opening an isolated test database."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    load_keys()
    conn = connect(":memory:")
    try:
        yield conn
    finally:
        conn.close()


@pytest.mark.parametrize(
    "email",
    [
        "jake@.com",
        "@email.com",
        "jake..doe@email.com",
        "jake@email..com",
        "jake@email",
        "jake@email.c",
        "jake@email.com extra",
        "jake@@email.com",
    ],
)
def test_register_rejects_malformed_email(registration_db, email):
    with pytest.raises(RegistrationError, match="valid email"):
        register_user(registration_db, "Jake", email, "Strong-pass-2026!")


def test_register_accepts_valid_looking_email(registration_db):
    user = register_user(
        registration_db, "Jake", "Jake@email.com", "Strong-pass-2026!"
    )

    assert user["email"] == "jake@email.com"
