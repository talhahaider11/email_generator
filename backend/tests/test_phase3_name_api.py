from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from main import app


def _login(client: TestClient) -> str:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "phase3-admin", "password": "Phase3-Strong!"},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


def test_phase3_name_endpoints():
    create_database_tables()
    with SessionLocal() as db:
        existing = db.query(Admin).filter(Admin.username == "phase3-admin").first()
        if existing:
            db.delete(existing)
            db.commit()
        db.add(
            Admin(
                username="phase3-admin",
                password_hash=hash_password("Phase3-Strong!"),
                full_name="Phase Three Admin",
                role="admin",
                is_active=True,
            )
        )
        db.commit()

    with TestClient(app) as client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}

        random_name = client.get("/api/v1/names/random", headers=headers)
        assert random_name.status_code == 200
        assert random_name.json()["display_name"]

        manual = client.post(
            "/api/v1/names/validate",
            headers=headers,
            json={"first_name": "  mary-jane  ", "last_name": "o'neill"},
        )
        assert manual.status_code == 200
        assert manual.json()["display_name"] == "Mary-Jane O'Neill"

        bulk = client.post(
            "/api/v1/names/generate",
            headers=headers,
            json={
                "count": 25,
                "first_name": "James",
                "last_name": "Smith",
                "domain": "example.com",
            },
        )
        assert bulk.status_code == 200
        body = bulk.json()
        assert body["count"] == 25
        assert len(body["identities"]) == 25
        assert len({item["display_name"] for item in body["identities"]}) == 25
        assert all(item["email_address"].endswith("@example.com") for item in body["identities"])


def test_manual_name_rejects_invalid_characters():
    create_database_tables()
    with SessionLocal() as db:
        if not db.query(Admin).filter(Admin.username == "phase3-admin").first():
            db.add(
                Admin(
                    username="phase3-admin",
                    password_hash=hash_password("Phase3-Strong!"),
                    full_name="Phase Three Admin",
                    role="admin",
                    is_active=True,
                )
            )
            db.commit()

    with TestClient(app) as client:
        token = _login(client)
        response = client.post(
            "/api/v1/names/validate",
            headers={"Authorization": f"Bearer {token}"},
            json={"first_name": "James<script>", "last_name": "Smith"},
        )
        assert response.status_code == 422
