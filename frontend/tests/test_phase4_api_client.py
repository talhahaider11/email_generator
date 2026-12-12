import os

from app.api.client import ApiClient
from app.api.endpoints import AUTH_LOGIN, NAME_GENERATE


def test_api_base_url_is_configurable(monkeypatch):
    monkeypatch.setenv("API_BASE_URL", "https://backend.example.test/")
    client = ApiClient()
    assert client.base_url == "https://backend.example.test"


def test_api_error_message_handles_detail():
    client = ApiClient()
    assert client.error_message(503, {"detail": "Backend unavailable"}) == "Backend unavailable"
    assert client.error_message(
        400,
        {"detail": {"code": "permission_denied", "message": "Admin consent is missing"}},
    ) == "Admin consent is missing"


def test_api_endpoints_are_under_api_v1():
    assert AUTH_LOGIN.startswith("/api/v1/")
    assert NAME_GENERATE.startswith("/api/v1/")
