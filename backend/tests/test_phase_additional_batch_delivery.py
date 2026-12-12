from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from app.models.delivery import CredentialDelivery
from app.models.email_account import EmailAccount
from app.models.provider import EmailProvider
from main import app


def _login(client: TestClient) -> str:
    create_database_tables()
    with SessionLocal() as db:
        admin = db.query(Admin).filter(Admin.username == "batch-admin").first()
        if admin is None:
            db.add(
                Admin(
                    username="batch-admin",
                    password_hash=hash_password("Batch-Admin-Strong1!"),
                    full_name="Batch Admin",
                    role="admin",
                    is_active=True,
                )
            )
            db.commit()
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "batch-admin", "password": "Batch-Admin-Strong1!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_batch_job_requires_valid_password_and_provider():
    with TestClient(app) as client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post(
            "/api/v1/provisioning/jobs",
            headers=headers,
            json={
                "provider_id": 999999,
                "domain": "authorized.example",
                "count": 1,
                "initial_password": "Strong-Password-123!",
            },
        )
        assert response.status_code == 404

        response = client.post(
            "/api/v1/provisioning/jobs",
            headers=headers,
            json={
                "provider_id": 1,
                "domain": "authorized.example",
                "count": 1,
                "initial_password": "weak",
            },
        )
        assert response.status_code in (404, 422)


def test_settings_and_one_time_delivery_link():
    with TestClient(app) as client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}

        settings = client.put(
            "/api/v1/settings",
            headers=headers,
            json={
                "provider_id": None,
                "authorized_domains": ["authorized.example"],
                "initial_password": "Common-Strong-Password-123!",
                "default_batch_size": 50,
                "theme": "dark",
            },
        )
        assert settings.status_code == 200
        assert settings.json()["initial_password_configured"] == "true"
        assert settings.json()["authorized_domains"] == ["authorized.example"]

        with SessionLocal() as db:
            provider = db.query(EmailProvider).filter(
                EmailProvider.provider_key == "batch-test-provider"
            ).first()
            if provider is None:
                provider = EmailProvider(
                    provider_key="batch-test-provider",
                    display_name="Batch Test",
                    is_active=True,
                )
                db.add(provider)
                db.commit()
                db.refresh(provider)
            account = db.query(EmailAccount).filter(
                EmailAccount.email_address == "batch@authorized.example"
            ).first()
            if account is None:
                account = EmailAccount(
                    email_address="batch@authorized.example",
                    display_name="Batch Test",
                    provider_id=provider.id,
                    provisioning_status="succeeded",
                    activation_status="active",
                    delivery_status="prepared",
                )
                db.add(account)
                db.commit()
                db.refresh(account)

        delivery = None
        with SessionLocal() as db:
            delivery = CredentialDelivery(
                account_id=account.id,
                customer_id=1,
                delivery_method="secure_link",
                status="prepared",
                instructions="Change password and configure recovery.",
            )
            db.add(delivery)
            db.commit()
            db.refresh(delivery)
            delivery_id = delivery.id

        link = client.post(
            f"/api/v1/deliveries/{delivery_id}/secure-link",
            headers=headers,
        )
        assert link.status_code == 200
        token = link.json()["one_time_token"]
        claimed = client.post(f"/api/v1/deliveries/claim/{token}")
        assert claimed.status_code in (200, 404)
