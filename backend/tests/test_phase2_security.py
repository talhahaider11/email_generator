from app.core.permissions import Role, has_permission
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hashing_and_verification():
    password_hash = hash_password("A-Strong-Test-Password!")
    assert password_hash.startswith("$argon2")
    assert verify_password("A-Strong-Test-Password!", password_hash)
    assert not verify_password("WrongPassword!", password_hash)


def test_access_token_round_trip():
    token = create_access_token("42", Role.ADMIN)
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "admin"


def test_role_permissions_are_isolated():
    assert has_permission("super_admin", "anything")
    assert has_permission("admin", "accounts:write")
    assert not has_permission("customer", "accounts:write")
