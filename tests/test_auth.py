from src.auth import hash_password, verify_password


def test_same_password_gives_different_hashes():
    first = hash_password("ana-secret-123")
    second = hash_password("ana-secret-123")
    assert first != second


def test_correct_password_is_verified():
    stored = hash_password("ana-secret-123")
    assert verify_password("ana-secret-123", stored) is True


def test_wrong_password_is_rejected():
    stored = hash_password("ana-secret-123")
    assert verify_password("wrong-password-999", stored) is False
