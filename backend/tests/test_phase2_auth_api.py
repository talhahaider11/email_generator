from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from main import app


def test_login_and_me_api():
    create_database_tables()
    with SessionLocal() as db:
        existing = db.query(Admin).filter(Admin.username == "phase2-admin").first()
        if existing:
            db.delete(existing)
            db.commit()
        db.add(
            Admin(
                username="phase2-admin",
                password_hash=hash_password("Phase2-Strong!"),
                full_name="Phase Two Admin",
                role="admin",
                is_active=True,
            )
        )
        db.commit()

    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"username": "phase2-admin", "password": "Phase2-Strong!"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]

        me = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me.status_code == 200
        assert me.json()["username"] == "phase2-admin"
