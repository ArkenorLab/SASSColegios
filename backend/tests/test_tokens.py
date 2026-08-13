import time

from app.core.tokens import generate_token, verify_token


def test_verify_token_roundtrip() -> None:
    token = generate_token({"user_id": 42}, salt="test-salt")

    payload = verify_token(token, salt="test-salt", max_age_seconds=60)

    assert payload == {"user_id": 42}


def test_verify_token_wrong_salt_fails() -> None:
    token = generate_token({"user_id": 42}, salt="salt-a")

    payload = verify_token(token, salt="salt-b", max_age_seconds=60)

    assert payload is None


def test_verify_token_expired_fails() -> None:
    token = generate_token({"user_id": 42}, salt="test-salt")
    # itsdangerous marca la hora con resolución de 1 segundo; con margen
    # amplio evitamos flakiness por alineación de límite de segundo.
    time.sleep(2.5)

    payload = verify_token(token, salt="test-salt", max_age_seconds=1)

    assert payload is None
