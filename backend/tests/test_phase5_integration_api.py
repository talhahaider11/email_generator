from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from app.models.customer import Customer
from app.models.email_account import EmailAccount
from app.models.provider import EmailProvider
from main import app


def _login(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "phase5-admin", "password": "Phase5-Strong!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _seed_admin() -> None:
    create_database_tables()
    with SessionLocal() as db:
        existing = db.query(Admin).filter(Admin.username == "phase5-admin").first()
        if existing:
            db.delete(existing)
            db.commit()
        db.add(
            Admin(
                username="phase5-admin",
                password_hash=hash_password("Phase5-Strong!"),
                full_name="Phase Five Admin",
                role="admin",
                is_active=True,
            )
        )
        db.commit()


def test_phase5_customer_account_dashboard_and_audit_routes():
    _seed_admin()
    with SessionLocal() as db:
        existing = db.query(Customer).filter(
            Customer.customer_number == "CUST-PHASE5"
        ).first()
        if existing is not None:
            db.delete(existing)
            db.commit()
    with TestClient(app) as client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}

        customer_response = client.post(
            "/api/v1/customers",
            headers=headers,
            json={
                "customer_number": "CUST-PHASE5",
                "full_name": "Phase Five Customer",
                "email": "phase5@example.com",
                "phone": "+1-555-0100",
            },
        )
        assert customer_response.status_code == 201
        assert customer_response.json()["email"] == "phase5@example.com"

        customers = client.get(
            "/api/v1/customers",
            headers=headers,
            params={"search": "Phase Five"},
        )
        assert customers.status_code == 200
        assert any(customer["email"] == "phase5@example.com" for customer in customers.json())

        dashboard = client.get("/api/v1/dashboard", headers=headers)
        assert dashboard.status_code == 200
        assert dashboard.json()["total_customers"] >= 1

        accounts = client.get("/api/v1/accounts", headers=headers)
        assert accounts.status_code == 200
        assert isinstance(accounts.json(), list)

        audit = client.get("/api/v1/audit", headers=headers)
        assert audit.status_code == 200
        assert any(item["action"] == "customer.create" for item in audit.json())


def test_phase5_account_deactivation():
    _seed_admin()
    with SessionLocal() as db:
        provider = db.query(EmailProvider).filter(
            EmailProvider.provider_key == "test-provider"
        ).first()
        if provider is None:
            provider = EmailProvider(
                provider_key="test-provider",
                display_name="Test Provider",
                is_active=True,
            )
            db.add(provider)
            db.commit()
            db.refresh(provider)

        account = db.query(EmailAccount).filter(
            EmailAccount.email_address == "phase5@test.example"
        ).first()
        if account is None:
            account = EmailAccount(
                email_address="phase5@test.example",
                display_name="Phase Five",
                provisioning_status="pending",
                activation_status="pending",
                provider_id=provider.id,
            )
            db.add(account)
            db.commit()
            db.refresh(account)

    with TestClient(app) as client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post(
            f"/api/v1/accounts/{account.id}/deactivate",
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["activation_status"] == "inactive"
