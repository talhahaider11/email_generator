from fastapi.testclient import TestClient

from app.core.security import (
    create_access_token,
    decrypt_sensitive,
    encrypt_sensitive,
    validate_password_policy,
)
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from app.core.security import hash_password
from main import app


def _seed_super_admin(username: str = "phase8-super") -> None:
    create_database_tables()
    with SessionLocal() as db:
        admin = db.query(Admin).filter(Admin.username == username).first()
        if admin is None:
            db.add(
                Admin(
                    username=username,
                    password_hash=hash_password("Phase8-Super-Strong!"),
                    full_name="Phase Eight Super Admin",
                    role="super_admin",
                    is_active=True,
                )
            )
            db.commit()


def _login(client: TestClient, username: str = "phase8-super") -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": "Phase8-Super-Strong!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_security_headers_and_customer_token_is_not_admin():
    _seed_super_admin()
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.headers["x-content-type-options"] == "nosniff"
        assert health.headers["x-frame-options"] == "DENY"
        assert health.headers["cache-control"] == "no-store"

        customer_token = create_access_token("999999", "customer")
        response = client.get(
            "/api/v1/dashboard",
            headers={"Authorization": f"Bearer {customer_token}"},
        )
        assert response.status_code == 401


def test_password_policy_and_sensitive_encryption():
    for weak in ("short", "lowercaseonlypassword", "ALLUPPERCASE123!", "MixedCasePassword"):
        try:
            validate_password_policy(weak)
            assert weak == "MixedCasePassword"
        except ValueError:
            pass

    validate_password_policy("Strong-Passw0rd!")
    ciphertext = encrypt_sensitive("Secret-Value")
    assert b"Secret-Value" not in ciphertext
    assert decrypt_sensitive(ciphertext) == "Secret-Value"


def test_login_requires_validation_and_backup_requires_super_admin():
    _seed_super_admin()
    with TestClient(app) as client:
        invalid = client.post(
            "/api/v1/auth/login",
            json={"username": "x", "password": "x"},
        )
        assert invalid.status_code == 422

        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}
        backup = client.post("/api/v1/security/backup", headers=headers)
        assert backup.status_code == 200
        assert backup.json()["backup_file"].endswith(".db")

        regular = Admin(
            username="phase8-admin",
            password_hash=hash_password("Phase8-Admin-Strong!"),
            full_name="Phase Eight Admin",
            role="admin",
            is_active=True,
        )
        with SessionLocal() as db:
            if db.query(Admin).filter(Admin.username == regular.username).first() is None:
                db.add(regular)
                db.commit()
                db.refresh(regular)

        regular_login = client.post(
            "/api/v1/auth/login",
            json={"username": "phase8-admin", "password": "Phase8-Admin-Strong!"},
        )
        assert regular_login.status_code == 200
        regular_headers = {
            "Authorization": f"Bearer {regular_login.json()['access_token']}"
        }
        denied = client.post(
            "/api/v1/security/backup",
            headers=regular_headers,
        )
        assert denied.status_code == 403
