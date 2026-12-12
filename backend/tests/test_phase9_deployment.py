from pathlib import Path

from fastapi.testclient import TestClient

from main import app


ROOT = Path(__file__).resolve().parents[2]


def test_phase9_health_and_openapi():
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["phase"] in (
            "9",
            "production-provisioning",
            "release-verification",
        )

        openapi = client.get("/openapi.json")
        assert openapi.status_code == 200
        assert "/api/v1/auth/login" in openapi.json()["paths"]
        assert "/api/v1/reports/export" in openapi.json()["paths"]
        assert "/api/v1/security/backup" in openapi.json()["paths"]


def test_phase9_deployment_artifacts_exist():
    required = [
        ROOT / "render.yaml",
        ROOT / "backend" / ".env.example",
        ROOT / "frontend" / ".env.example",
        ROOT / "backend" / "EmailGeneratorBackend.spec",
        ROOT / "frontend" / "EmailGeneratorFrontend.spec",
        ROOT / "scripts" / "run_all_tests.ps1",
        ROOT / "scripts" / "build_backend.ps1",
        ROOT / "scripts" / "build_frontend.ps1",
        ROOT / "scripts" / "run_local.ps1",
    ]
    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    assert not missing, f"Missing: {missing}"
