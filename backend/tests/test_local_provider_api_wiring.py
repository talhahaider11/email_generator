from types import SimpleNamespace

from app.core.config import Settings
from app.providers.base import AvailabilityResult
from app.providers.google_workspace import GoogleWorkspaceProvider
from app.providers.microsoft365 import Microsoft365Provider


def test_google_workspace_uses_service_account_json_and_directory_insert(
    monkeypatch,
):
    from google.oauth2 import service_account
    import googleapiclient.discovery

    calls = {}

    class Credentials:
        def with_subject(self, subject):
            calls["subject"] = subject
            return self

    monkeypatch.setenv(
        "GOOGLE_SERVICE_ACCOUNT_JSON",
        '{"type":"service_account","client_email":"service@example.test"}',
    )
    monkeypatch.setenv(
        "GOOGLE_DELEGATED_ADMIN_EMAIL",
        "admin@example.test",
    )
    monkeypatch.setattr(
        service_account.Credentials,
        "from_service_account_info",
        lambda info, scopes: calls.update(info=info, scopes=scopes) or Credentials(),
    )
    service = object()
    monkeypatch.setattr(
        googleapiclient.discovery,
        "build",
        lambda *args, **kwargs: service,
    )

    provider = GoogleWorkspaceProvider({"domain": "example.test"})
    assert provider._get_service() is service
    assert calls["subject"] == "admin@example.test"
    assert calls["info"]["type"] == "service_account"
    assert "https://www.googleapis.com/auth/admin.directory.user" in calls["scopes"]

    class InsertRequest:
        def execute(self):
            return {"id": "google-user-id"}

    class Users:
        def insert(self, *, body):
            calls["body"] = body
            return InsertRequest()

    class FakeDirectoryService:
        def users(self):
            return Users()

    provider.check_availability = lambda email: AvailabilityResult(True)
    provider._get_service = lambda: FakeDirectoryService()
    result = provider.provision_user(
        email_address="jane.doe@example.test",
        display_name="Jane Doe",
        first_name="Jane",
        last_name="Doe",
        initial_password="Strong-Password-123!",
    )
    assert result.confirmed
    assert result.external_account_id == "google-user-id"
    assert calls["body"]["primaryEmail"] == "jane.doe@example.test"
    assert calls["body"]["password"] == "Strong-Password-123!"
    assert calls["body"]["changePasswordAtNextLogin"] is True


def test_microsoft_graph_creates_user_and_assigns_configured_license_and_group(
    monkeypatch,
):
    import requests

    monkeypatch.setenv("MS_TENANT_ID", "tenant-guid")
    monkeypatch.setenv("MS_CLIENT_ID", "client-guid")
    monkeypatch.setenv("MS_CLIENT_SECRET", "test-secret")
    calls = []

    class Response:
        def __init__(self, status_code, payload=None):
            self.status_code = status_code
            self._payload = payload or {}

        def json(self):
            return self._payload

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        if url.endswith("/users"):
            return Response(201, {"id": "graph-user-id"})
        return Response(204)

    monkeypatch.setattr(requests, "post", fake_post)
    provider = Microsoft365Provider(
        {
            "domain": "example.test",
            "usage_location": "US",
            "license_sku_ids": "sku-guid",
            "group_ids": "group-guid",
        }
    )
    provider.check_availability = lambda email: AvailabilityResult(True)
    provider._headers = lambda: {"Authorization": "Bearer test-token"}

    result = provider.provision_user(
        email_address="jane.doe@example.test",
        display_name="Jane Doe",
        first_name="Jane",
        last_name="Doe",
        initial_password="Strong-Password-123!",
    )

    assert result.confirmed
    assert result.external_account_id == "graph-user-id"
    assert len(calls) == 3
    user_body = calls[0][1]["json"]
    assert user_body["userPrincipalName"] == "jane.doe@example.test"
    assert user_body["usageLocation"] == "US"
    assert user_body["passwordProfile"]["password"] == "Strong-Password-123!"
    assert calls[1][0].endswith("/users/graph-user-id/assignLicense")
    assert calls[1][1]["json"]["addLicenses"][0]["skuId"] == "sku-guid"
    assert calls[2][0].endswith("/groups/group-guid/members/$ref")
    assert result.warnings == ()


def test_google_directory_assigns_configured_group_and_license(monkeypatch):
    monkeypatch.setenv(
        "GOOGLE_SERVICE_ACCOUNT_JSON",
        '{"type":"service_account","client_email":"service@example.test"}',
    )
    monkeypatch.setenv(
        "GOOGLE_DELEGATED_ADMIN_EMAIL",
        "admin@example.test",
    )
    calls = []

    class Request:
        def __init__(self, value):
            self.value = value

        def execute(self):
            return self.value

    class Users:
        def insert(self, *, body):
            calls.append(("create", body))
            return Request({"id": "google-user-id"})

    class Members:
        def insert(self, *, groupKey, body):
            calls.append(("group", groupKey, body))
            return Request({"id": "group-member-id"})

    class DirectoryService:
        def users(self):
            return Users()

        def members(self):
            return Members()

    class LicenseAssignments:
        def insert(self, **kwargs):
            calls.append(("license", kwargs))
            return Request({"skuId": kwargs["skuId"]})

    class LicensingService:
        def licenseAssignments(self):
            return LicenseAssignments()

    provider = GoogleWorkspaceProvider(
        {
            "domain": "example.test",
            "group_ids": "staff@example.test",
            "license_product_id": "workspace-product",
            "license_sku_id": "workspace-sku",
        }
    )
    provider.check_availability = lambda email: AvailabilityResult(True)
    provider._get_service = lambda: DirectoryService()
    provider._get_licensing_service = lambda: LicensingService()

    result = provider.provision_user(
        email_address="jane.doe@example.test",
        display_name="Jane Doe",
        first_name="Jane",
        last_name="Doe",
        initial_password="Strong-Password-123!",
    )

    assert result.confirmed
    assert result.external_account_id == "google-user-id"
    assert (
        "group",
        "staff@example.test",
        {"email": "jane.doe@example.test", "role": "MEMBER"},
    ) in calls
    assert any(call[0] == "license" for call in calls)
    assert result.warnings == ()


def test_microsoft_graph_returns_partial_assignment_warning(monkeypatch):
    import requests

    monkeypatch.setenv("MS_TENANT_ID", "tenant-guid")
    monkeypatch.setenv("MS_CLIENT_ID", "client-guid")
    monkeypatch.setenv("MS_CLIENT_SECRET", "test-secret")

    class Response:
        status_code = 201

        def __init__(self, payload):
            self.payload = payload

        def json(self):
            return self.payload

    responses = [
        Response({"id": "graph-user-id"}),
        SimpleNamespace(
            status_code=403,
            json=lambda: {
                "error": {
                    "code": "Authorization_RequestDenied",
                    "message": "Admin consent is missing",
                }
            },
        ),
    ]
    monkeypatch.setattr(requests, "post", lambda *args, **kwargs: responses.pop(0))
    provider = Microsoft365Provider(
        {
            "domain": "example.test",
            "usage_location": "US",
            "license_sku_ids": "sku-guid",
        }
    )
    provider.check_availability = lambda email: AvailabilityResult(True)
    provider._headers = lambda: {"Authorization": "Bearer test-token"}

    result = provider.provision_user(
        email_address="jane.doe@example.test",
        display_name="Jane Doe",
        first_name="Jane",
        last_name="Doe",
        initial_password="Strong-Password-123!",
    )

    assert result.confirmed
    assert result.external_account_id == "graph-user-id"
    assert result.warnings == (
        "Account created, but license assignment failed: "
        "Authorization_RequestDenied: Admin consent is missing",
    )


def test_settings_accept_secret_aliases():
    settings = Settings(
        SECRET_KEY="local-jwt-secret",
        ENCRYPTION_KEY="local-encryption-key",
    )
    assert settings.jwt_secret_key == "local-jwt-secret"
    assert settings.credential_encryption_key == "local-encryption-key"
