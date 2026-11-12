"""Tests unitarios de utilidades de seguridad."""

from app.core.security import (
    generate_activation_token,
    generate_session_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password() -> None:
    pwd = "MiContraseñaSegura123!"
    hashed = hash_password(pwd)
    assert hashed != pwd
    assert verify_password(pwd, hashed) is True
    assert verify_password("wrong", hashed) is False


def test_session_token_is_unique_and_long() -> None:
    t1 = generate_session_token()
    t2 = generate_session_token()
    assert t1 != t2
    assert len(t1) >= 40


def test_activation_token_is_unique() -> None:
    t1 = generate_activation_token()
    t2 = generate_activation_token()
    assert t1 != t2
    assert len(t1) >= 32