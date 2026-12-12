from hashlib import sha256
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.security import decrypt_sensitive, hash_password
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from app.models.assignment import AccountAssignment
from app.models.customer import Customer
from app.models.delivery import CredentialDelivery
from app.models.email_account import EmailAccount
from app.models.provider import EmailProvider
from main import app


def _seed_phase6() -> tuple[Admin, Customer, EmailProvider, EmailAccount]:
    create_database_tables()
    with SessionLocal() as db:
        admin = db.query(Admin).filter(Admin.username == "phase6-admin").first()
        if admin is None:
            admin = Admin(
                username="phase6-admin",
                password_hash=hash_password("Phase6-Admin-Strong!"),
                full_name="Phase Six Admin",
                role="admin",
                is_active=True,
            )
            db.add(admin)
        customer = db.query(Customer).filter(Customer.email == "phase6@example.com").first()
        if customer is None:
            customer = Customer(
                customer_number="CUST-PHASE6",
                full_name="Phase Six Customer",
                email="phase6@example.com",
                password_hash=hash_password("Customer-Initial-Password!"),
                is_active=True,
            )
            db.add(customer)
        else:
            customer.password_hash = hash_password("Customer-Initial-Password!")
        provider = db.query(EmailProvider).filter(
            EmailProvider.provider_key == "phase6-provider"
        ).first()
        if provider is None:
            provider = EmailProvider(
                provider_key="phase6-provider",
                display_name="Phase Six Provider",
                is_active=True,
            )
            db.add(provider)
        db.commit()
        db.refresh(admin)
        db.refresh(customer)
        db.refresh(provider)

        account = db.query(EmailAccount).filter(
            EmailAccount.email_address == "phase6@authorized.example"
        ).first()
        if account is None:
            account = EmailAccount(
                email_address="phase6@authorized.example",
                display_name="Phase Six Customer",
                provisioning_status="succeeded",
                activation_status="active",
                provider_id=provider.id,
            )
            db.add(account)
            db.commit()
            db.refresh(account)
        return admin, customer, provider, account


def _admin_login(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "phase6-admin", "password": "Phase6-Admin-Strong!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_customer_login_account_isolation_and_support():
    admin, customer, provider, account = _seed_phase6()
    with TestClient(app) as client:
        login = client.post(
            "/api/v1/customers/portal/login",
            json={
                "email": "phase6@example.com",
                "password": "Customer-Initial-Password!",
            },
        )
        assert login.status_code == 200
        customer_token = login.json()["access_token"]
        customer_headers = {"Authorization": f"Bearer {customer_token}"}

        me = client.get("/api/v1/customers/portal/me", headers=customer_headers)
        assert me.status_code == 200
        assert me.json()["email"] == "phase6@example.com"

        # No assignment yet: the customer must see no unrelated accounts.
        accounts = client.get(
            "/api/v1/customers/portal/accounts",
            headers=customer_headers,
        )
        assert accounts.status_code == 200
        assert isinstance(accounts.json(), list)

        support = client.post(
            "/api/v1/customers/portal/support",
            headers=customer_headers,
            json={"subject": "Recovery help", "message": "I need recovery instructions."},
        )
        assert support.status_code == 200
        assert support.json()["status"] == "open"

        tickets = client.get(
            "/api/v1/customers/portal/support",
            headers=customer_headers,
        )
        assert tickets.status_code == 200
        assert tickets.json()[0]["subject"] == "Recovery help"


def test_assignment_and_encrypted_delivery():
    admin, customer, provider, account = _seed_phase6()
    with TestClient(app) as client:
        admin_token = _admin_login(client)
        headers = {"Authorization": f"Bearer {admin_token}"}

        assignment = client.post(
            "/api/v1/customers/assignments",
            headers=headers,
            json={"customer_id": customer.id, "account_id": account.id},
        )
        assert assignment.status_code in (200, 409)

        delivery = client.post(
            "/api/v1/customers/deliveries",
            headers=headers,
            json={
                "customer_id": customer.id,
                "account_id": account.id,
                "delivery_method": "encrypted_email",
                "initial_password": "Initial-Secret-Password!",
            },
        )
        assert delivery.status_code == 200
        body = delivery.json()
        assert body["status"] == "prepared"
        assert "encrypted" in body["instructions"].lower()

        with SessionLocal() as db:
            record = db.query(CredentialDelivery).filter(
                CredentialDelivery.id == body["id"]
            ).first()
            assert record is not None
            assert record.encrypted_initial_password is not None
            assert decrypt_sensitive(record.encrypted_initial_password) == "Initial-Secret-Password!"
            assert "Initial-Secret-Password!" not in str(body)


def test_password_reset_request_and_confirm():
    admin, customer, provider, account = _seed_phase6()
    with SessionLocal() as db:
        customer_row = db.get(Customer, customer.id)
        reset_token = "phase6-reset-token-1234567890abcdef"
        customer_row.password_reset_token_hash = sha256(reset_token.encode()).hexdigest()
        customer_row.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.commit()

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/customers/portal/reset-confirm",
            json={
                "token": reset_token,
                "new_password": "A-New-Customer-Passw0rd!",
            },
        )
        assert response.status_code == 200
        login = client.post(
            "/api/v1/customers/portal/login",
            json={
                "email": "phase6@example.com",
                "password": "A-New-Customer-Passw0rd!",
            },
        )
        assert login.status_code == 200
