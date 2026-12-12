from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from app.models.assignment import AccountAssignment
from app.models.customer import Customer
from app.models.email_account import EmailAccount
from app.models.provider import EmailProvider
from main import app


def _seed_report_data() -> str:
    create_database_tables()
    with SessionLocal() as db:
        admin = db.query(Admin).filter(Admin.username == "phase7-admin").first()
        if admin is None:
            admin = Admin(
                username="phase7-admin",
                password_hash=hash_password("Phase7-Admin-Strong!"),
                full_name="Phase Seven Admin",
                role="admin",
                is_active=True,
            )
            db.add(admin)

        provider = db.query(EmailProvider).filter(
            EmailProvider.provider_key == "phase7-provider"
        ).first()
        if provider is None:
            provider = EmailProvider(
                provider_key="phase7-provider",
                display_name="Phase Seven Provider",
                is_active=True,
            )
            db.add(provider)

        customer = db.query(Customer).filter(
            Customer.customer_number == "CUST-PHASE7"
        ).first()
        if customer is None:
            customer = Customer(
                customer_number="CUST-PHASE7",
                full_name="Phase Seven Customer",
                email="phase7@example.com",
                is_active=True,
            )
            db.add(customer)

        db.commit()
        db.refresh(admin)
        db.refresh(provider)
        db.refresh(customer)

        account = db.query(EmailAccount).filter(
            EmailAccount.email_address == "phase7@authorized.example"
        ).first()
        if account is None:
            account = EmailAccount(
                email_address="phase7@authorized.example",
                display_name="Phase Seven Customer",
                provisioning_status="succeeded",
                activation_status="active",
                provider_id=provider.id,
            )
            db.add(account)
            db.commit()
            db.refresh(account)

        assignment = db.query(AccountAssignment).filter(
            AccountAssignment.account_id == account.id
        ).first()
        if assignment is None:
            db.add(
                AccountAssignment(
                    account_id=account.id,
                    customer_id=customer.id,
                    ownership_status="assigned",
                )
            )
            db.commit()

        return str(admin.id)


def _login(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "phase7-admin", "password": "Phase7-Admin-Strong!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_csv_report_export_is_authorized_and_credential_safe():
    _seed_report_data()
    with TestClient(app) as client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}

        unauthorized = client.get("/api/v1/reports/export")
        assert unauthorized.status_code == 401

        response = client.get(
            "/api/v1/reports/export",
            headers=headers,
            params={"format": "csv", "report_type": "successful"},
        )
        assert response.status_code == 200
        assert response.headers["content-disposition"].endswith(".csv\"")
        assert response.headers["cache-control"] == "no-store"
        text = response.text
        assert "phase7@authorized.example" in text
        assert "Provisioning Status" in text
        assert "password" not in text.lower()
        assert "initial_password" not in text.lower()


def test_excel_report_export_and_invalid_date_range():
    _seed_report_data()
    with TestClient(app) as client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}

        response = client.get(
            "/api/v1/reports/export",
            headers=headers,
            params={"format": "xlsx", "report_type": "all"},
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith(
            "application/vnd.openxmlformats-officedocument"
        )
        assert response.content[:2] == b"PK"

        invalid = client.get(
            "/api/v1/reports/export",
            headers=headers,
            params={
                "format": "csv",
                "date_from": "2026-12-31",
                "date_to": "2026-01-01",
            },
        )
        assert invalid.status_code == 422
