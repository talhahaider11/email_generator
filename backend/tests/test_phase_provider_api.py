from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from app.models.provider import EmailProvider
from main import app


def _login(client: TestClient) -> str:
    create_database_tables()
    with SessionLocal() as db:
        admin = db.query(Admin).filter(Admin.username == "provider-admin").first()
        if admin is None:
            db.add(
                Admin(
                    username="provider-admin",
                    password_hash=hash_password("Provider-Admin-Strong1!"),
                    full_name="Provider Admin",
                    role="admin",
                    is_active=True,
                )
            )
            db.commit()
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "provider-admin", "password": "Provider-Admin-Strong1!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_provider_configuration_api_never_accepts_plain_secret_configuration():
    with TestClient(app) as client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}

        secret = client.post(
            "/api/v1/providers",
            headers=headers,
            json={
                "provider_key": "google_workspace",
                "display_name": "Google Sandbox",
                "credential_reference": "GOOGLE_WORKSPACE_CREDENTIAL_FILE",
                "configuration": {
                    "domain": "example.com",
                    "admin_email": "admin@example.com",
                    "client_secret": "must-not-be-stored",
                },
            },
        )
        assert secret.status_code == 422

        provider = client.post(
            "/api/v1/providers",
            headers=headers,
            json={
                "provider_key": "google_workspace",
                "display_name": "Google Sandbox",
                "credential_reference": "GOOGLE_WORKSPACE_CREDENTIAL_FILE",
                "configuration": {
                    "domain": "example.com",
                    "admin_email": "admin@example.com",
                    "customer_id": "my_customer",
                },
            },
        )
        assert provider.status_code in (201, 409)
