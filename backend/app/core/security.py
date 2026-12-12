"""Authentication and cryptographic security helpers."""

from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from jose import JWTError, jwt
from cryptography.fernet import Fernet
from hashlib import sha256
from base64 import urlsafe_b64encode

from app.core.config import get_settings

password_hasher = PasswordHasher()


def _credential_fernet() -> Fernet:
    settings = get_settings()
    material = (
        settings.credential_encryption_key
        or settings.jwt_secret_key
    ).encode("utf-8")
    key = urlsafe_b64encode(sha256(material).digest())
    return Fernet(key)


def encrypt_sensitive(value: str) -> bytes:
    return _credential_fernet().encrypt(value.encode("utf-8"))


def decrypt_sensitive(value: bytes) -> str:
    return _credential_fernet().decrypt(value).decode("utf-8")


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def validate_password_policy(password: str) -> None:
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters")
    if not any(character.isupper() for character in password):
        raise ValueError("Password must contain at least one uppercase letter")
    if not any(character.islower() for character in password):
        raise ValueError("Password must contain at least one lowercase letter")
    if not any(character.isdigit() for character in password):
        raise ValueError("Password must contain at least one digit")
    if not any(not character.isalnum() for character in password):
        raise ValueError("Password must contain at least one special character")


def create_access_token(subject: str, role: str, session_version: int = 0) -> str:
    settings = get_settings()
    expires = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {
        "sub": subject,
        "role": role,
        "exp": expires,
        "type": "access",
        "sv": session_version,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError as exc:
        raise ValueError("Invalid or expired access token") from exc

    if payload.get("type") != "access":
        raise ValueError("Invalid token type")
    return payload
