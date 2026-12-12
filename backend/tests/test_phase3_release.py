from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import hash_password
from app.database.connection import SessionLocal, create_database_tables
from app.models.admin import Admin
from main import app


def _seed_super_admin(username: str = "release-super") -> str:
    create_database_tables()
    with SessionLocal() as db:
        admin = db.query(Admin).filter(Admin.username == username).first()
        if admin is None:
            admin = Admin(
                username=username,
                password_hash=hash_password("Release-Super-Strong1!"),
                full_name="Release Super",
                role="super_admin",
                is_active=True,
            )
            db.add(admin)
            db.commit()
    return username


def _login(client: TestClient, username: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": "Release-Super-Strong1!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_production_settings_validation():
    Settings(
        app_environment="development",
        jwt_secret_key="short",
        credential_encryption_key="",
        database_url="sqlite:///./test.db",
    ).validate_release_configuration()

    production = Settings(
        app_environment="production",
        jwt_secret_key="a" * 32,
        credential_encryption_key="b" * 32,
        database_url="postgresql+psycopg://postgres:secret@localhost/email_generator",
        cors_origins="https://admin.example.com",
    )
    production.validate_release_configuration()

    invalid = Settings(
        app_environment="production",
        jwt_secret_key="replace-with-a-long-random-secret",
        credential_encryption_key="c" * 32,
        database_url="sqlite:///./test.db",
    )
    try:
        invalid.validate_release_configuration()
        assert False
    except RuntimeError:
        pass


def test_render_postgres_urls_use_installed_psycopg_driver():
    for database_url in (
        "postgresql://user:secret@host/database",
        "postgres://user:secret@host/database",
    ):
        settings = Settings(
            app_environment="production",
            jwt_secret_key="a" * 32,
            credential_encryption_key="b" * 32,
            database_url=database_url,
        )
        settings.validate_release_configuration()
        assert settings.sqlalchemy_database_url == (
            "postgresql+psycopg://user:secret@host/database"
        )


def test_admin_lifecycle_and_session_revocation():
    username = _seed_super_admin()
    with TestClient(app) as client:
        token = _login(client, username)
        headers = {"Authorization": f"Bearer {token}"}

        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200

        create = client.post(
            "/api/v1/admins",
            headers=headers,
            json={
                "username": "release-support",
                "full_name": "Release Support",
                "password": "Release-Support-Strong1!",
                "role": "support",
                "is_active": True,
            },
        )
        assert create.status_code in (201, 409)

        logout = client.post("/api/v1/auth/logout", headers=headers)
        assert logout.status_code == 200

        revoked = client.get("/api/v1/auth/me", headers=headers)
        assert revoked.status_code == 401
