import pytest

from auth.passwords import (
    PasswordError,
    hash_password,
    validate_password,
    verify_password,
)


def test_hash_is_salted_and_verifiable():
    first = hash_password("correct-horse")
    second = hash_password("correct-horse")

    assert first != second
    assert verify_password("correct-horse", first)
    assert verify_password("correct-horse", second)


def test_verify_rejects_wrong_password():
    password_hash = hash_password("correct-horse")

    assert verify_password("wrong-horse", password_hash) is False


def test_verify_rejects_malformed_hash():
    assert verify_password("correct-horse", "not-a-real-hash") is False
    assert verify_password("correct-horse", None) is False


def test_short_password_is_rejected():
    with pytest.raises(PasswordError, match="at least"):
        validate_password("short")
    with pytest.raises(PasswordError):
        hash_password("short")


def test_non_string_password_is_rejected():
    with pytest.raises(PasswordError, match="string"):
        validate_password(12345678)
