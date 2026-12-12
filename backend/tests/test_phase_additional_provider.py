from app.providers.base import (
    AvailabilityResult,
    DuplicateAccountError,
    ProvisioningResult,
)
from app.providers.google_workspace import GoogleWorkspaceProvider
from app.providers.microsoft365 import Microsoft365Provider
from app.providers.registry import create_provider_client
from app.providers.base import QuotaExceededError


class MockProvider:
    provider_key = "google_workspace"

    def check_availability(self, email_address: str) -> AvailabilityResult:
        if email_address == "duplicate@example.com":
            return AvailabilityResult(False, "already exists")
        return AvailabilityResult(True)

    def provision_user(
        self,
        *,
        email_address: str,
        display_name: str,
        first_name: str,
        last_name: str,
        initial_password: str | None = None,
    ) -> ProvisioningResult:
        if email_address == "duplicate@example.com":
            raise DuplicateAccountError(email_address)
        if email_address == "quota@example.com":
            raise QuotaExceededError()
        if not initial_password:
            raise ValueError("initial password required")
        return ProvisioningResult(
            confirmed=True,
            external_account_id="provider-id-123",
            raw_status="created",
        )

    def deactivate_user(self, external_account_id: str) -> bool:
        return external_account_id == "provider-id-123"


def test_provider_registry_rejects_unknown_provider():
    try:
        create_provider_client("unknown_provider", {})
        assert False
    except Exception as exc:
        assert "Unsupported provider" in str(exc)


def test_mock_availability_and_confirmed_provisioning():
    provider = MockProvider()
    assert provider.check_availability("new@example.com").available
    duplicate = provider.check_availability("duplicate@example.com")
    assert not duplicate.available

    result = provider.provision_user(
        email_address="new@example.com",
        display_name="James Smith",
        first_name="James",
        last_name="Smith",
        initial_password="Strong-Password-123!",
    )
    assert result.confirmed
    assert result.external_account_id == "provider-id-123"
    assert provider.deactivate_user("provider-id-123")


def test_mock_duplicate_and_quota_errors():
    provider = MockProvider()
    try:
        provider.provision_user(
            email_address="duplicate@example.com",
            display_name="James Smith",
            first_name="James",
            last_name="Smith",
            initial_password="Strong-Password-123!",
        )
        assert False
    except DuplicateAccountError as exc:
        assert exc.code == "duplicate_account"

    try:
        provider.provision_user(
            email_address="quota@example.com",
            display_name="James Smith",
            first_name="James",
            last_name="Smith",
            initial_password="Strong-Password-123!",
        )
        assert False
    except QuotaExceededError as exc:
        assert exc.retryable
