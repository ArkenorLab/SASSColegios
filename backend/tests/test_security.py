from app.core.security import hash_password, verify_password


def test_verify_password_roundtrip() -> None:
    password_hash = hash_password("Sup3rSecret!")

    assert verify_password("Sup3rSecret!", password_hash) is True


def test_verify_password_rejects_wrong_password() -> None:
    password_hash = hash_password("Sup3rSecret!")

    assert verify_password("otra-clave", password_hash) is False
