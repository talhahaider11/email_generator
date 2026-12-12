import json
import os
from pathlib import Path
from typing import Any

from app.providers.base import (
    AuthenticationError,
    AvailabilityResult,
    DuplicateAccountError,
    EmailProviderClient,
    NetworkProviderError,
    ProvisioningResult,
    QuotaExceededError,
)
from app.providers.provider_configuration_error import ProviderConfigurationError


def _google_api_message(error: Exception) -> str:
    content = getattr(error, "content", None)
    if content:
        try:
            payload = json.loads(content)
            details = payload.get("error", {})
            if isinstance(details, dict) and details.get("message"):
                return str(details["message"])
        except (TypeError, ValueError):
            pass
    status = getattr(getattr(error, "resp", None), "status", None)
    if status:
        return f"Google Workspace API returned HTTP {status}"
    return f"Google Workspace request failed ({type(error).__name__})"


class GoogleWorkspaceProvider(EmailProviderClient):
    provider_key = "google_workspace"

    def __init__(self, configuration: dict[str, Any]) -> None:
        self.customer_id = str(configuration.get("customer_id", "my_customer"))
        self.domain = str(
            configuration.get("domain")
            or os.getenv("GOOGLE_WORKSPACE_DOMAIN")
            or ""
        )
        self.admin_email = str(
            configuration.get("admin_email")
            or os.getenv("GOOGLE_DELEGATED_ADMIN_EMAIL")
            or os.getenv("GOOGLE_WORKSPACE_ADMIN_EMAIL")
            or ""
        )
        credential_reference = configuration.get("credential_reference")
        credential_value = (
            os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
            or os.getenv("GOOGLE_WORKSPACE_CREDENTIAL_FILE")
        )
        if not credential_value and credential_reference:
            credential_value = os.getenv(str(credential_reference)) or str(
                credential_reference
            )
        self.credential_value = credential_value
        self.group_ids = [
            item.strip()
            for item in str(
                configuration.get("group_ids")
                or os.getenv("GOOGLE_GROUP_IDS")
                or ""
            ).split(",")
            if item.strip()
        ]
        self.license_product_id = str(
            configuration.get("license_product_id")
            or os.getenv("GOOGLE_LICENSE_PRODUCT_ID")
            or ""
        )
        self.license_sku_id = str(
            configuration.get("license_sku_id")
            or os.getenv("GOOGLE_LICENSE_SKU_ID")
            or ""
        )
        if not self.credential_value:
            raise AuthenticationError(
                "Set GOOGLE_SERVICE_ACCOUNT_JSON to a service-account JSON file path "
                "or a JSON object"
            )
        if not self.admin_email:
            raise AuthenticationError(
                "Set GOOGLE_DELEGATED_ADMIN_EMAIL to an authorized Workspace admin"
            )
        self._service = None
        self._licensing_service = None

    def _get_credentials(self):
        try:
            from google.oauth2 import service_account
        except ImportError as exc:
            raise AuthenticationError(
                "Google provider packages are not installed"
            ) from exc

        try:
            value = str(self.credential_value).strip()
            scopes = [
                "https://www.googleapis.com/auth/admin.directory.user",
                "https://www.googleapis.com/auth/admin.directory.user.security",
            ]
            if self.group_ids:
                scopes.append(
                    "https://www.googleapis.com/auth/admin.directory.group.member"
                )
            if self.license_product_id and self.license_sku_id:
                scopes.append("https://www.googleapis.com/auth/apps.licensing")
            if value.startswith("{"):
                credential_info = json.loads(value)
                credentials = service_account.Credentials.from_service_account_info(
                    credential_info,
                    scopes=scopes,
                )
            else:
                credential_path = Path(value).expanduser()
                if not credential_path.is_file():
                    raise ProviderConfigurationError(
                        "Google service-account JSON path does not exist; set "
                        "GOOGLE_SERVICE_ACCOUNT_JSON to a file path or JSON object"
                    )
                credentials = service_account.Credentials.from_service_account_file(
                    str(credential_path),
                    scopes=scopes,
                )
            return credentials.with_subject(self.admin_email)
        except ProviderConfigurationError:
            raise
        except Exception as exc:
            raise AuthenticationError(
                f"Google Workspace authentication failed: {type(exc).__name__}"
            ) from exc

    def _get_service(self):
        if self._service is not None:
            return self._service
        try:
            from googleapiclient.discovery import build

            credentials = self._get_credentials()
            self._service = build("admin", "directory_v1", credentials=credentials)
            return self._service
        except ProviderConfigurationError:
            raise
        except Exception as exc:
            raise AuthenticationError(
                f"Google Workspace Directory API initialization failed: {type(exc).__name__}"
            ) from exc

    def _get_licensing_service(self):
        if self._licensing_service is not None:
            return self._licensing_service
        try:
            from googleapiclient.discovery import build

            self._licensing_service = build(
                "licensing",
                "v1",
                credentials=self._get_credentials(),
            )
            return self._licensing_service
        except Exception as exc:
            raise AuthenticationError(
                f"Google Workspace Licensing API initialization failed: {type(exc).__name__}"
            ) from exc

    def check_availability(self, email_address: str) -> AvailabilityResult:
        try:
            service = self._get_service()
            try:
                service.users().get(userKey=email_address, projection="basic").execute()
            except Exception as exc:
                code = getattr(exc, "resp", None)
                status = getattr(code, "status", None)
                if status == 404:
                    return AvailabilityResult(True)
                if status == 403:
                    raise AuthenticationError(
                        f"Google Workspace permission denied: {_google_api_message(exc)}"
                    )
                if status == 429:
                    raise QuotaExceededError(_google_api_message(exc))
                if status == 401:
                    raise AuthenticationError(
                        f"Google Workspace authentication failed: {_google_api_message(exc)}"
                    )
                raise NetworkProviderError(
                    f"Google Workspace availability check failed: {_google_api_message(exc)}"
                )
            return AvailabilityResult(False, "Email address is already assigned")
        except (AuthenticationError, QuotaExceededError):
            raise
        except Exception as exc:
            raise NetworkProviderError(
                f"Google Workspace availability check failed: {type(exc).__name__}"
            ) from exc

    def provision_user(
        self,
        *,
        email_address: str,
        display_name: str,
        first_name: str,
        last_name: str,
        initial_password: str | None = None,
    ) -> ProvisioningResult:
        if self.domain and email_address.rsplit("@", 1)[-1].lower() != self.domain.lower():
            raise ProviderConfigurationError(
                f"Email domain must match the configured Google Workspace domain {self.domain}"
            )
        availability = self.check_availability(email_address)
        if not availability.available:
            raise DuplicateAccountError(email_address)
        if initial_password is None:
            raise ProviderConfigurationError(
                "Google Workspace provisioning requires an initial password"
            )

        body = {
            "primaryEmail": email_address,
            "name": {
                "givenName": first_name,
                "familyName": last_name,
                "fullName": display_name,
            },
            "password": initial_password,
            "changePasswordAtNextLogin": True,
        }
        try:
            response = (
                self._get_service()
                .users()
                .insert(body=body)
                .execute()
            )
        except Exception as exc:
            status = getattr(getattr(exc, "resp", None), "status", None)
            if status == 409:
                raise DuplicateAccountError(email_address)
            if status == 403:
                raise AuthenticationError(
                    "Google Workspace provisioning permission denied: "
                    f"{_google_api_message(exc)}"
                )
            if status == 429:
                raise QuotaExceededError(_google_api_message(exc))
            if status == 401:
                raise AuthenticationError(
                    f"Google Workspace authentication failed: {_google_api_message(exc)}"
                )
            if status == 400:
                raise ProviderConfigurationError(
                    f"Google Workspace rejected the user: {_google_api_message(exc)}"
                )
            raise NetworkProviderError(
                f"Google Workspace provisioning failed: {_google_api_message(exc)}"
            ) from exc

        external_id = response.get("id")
        if not external_id:
            raise NetworkProviderError(
                "Google Workspace returned no confirmed external account ID"
            )
        warnings: list[str] = []
        for group_id in self.group_ids:
            try:
                (
                    self._get_service()
                    .members()
                    .insert(
                        groupKey=group_id,
                        body={"email": email_address, "role": "MEMBER"},
                    )
                    .execute()
                )
            except Exception as exc:
                warnings.append(
                    f"Account created, but Google group {group_id} assignment failed: "
                    f"{_google_api_message(exc)}"
                )

        if self.license_product_id and self.license_sku_id:
            try:
                (
                    self._get_licensing_service()
                    .licenseAssignments()
                    .insert(
                        productId=self.license_product_id,
                        skuId=self.license_sku_id,
                        userId=email_address,
                        body={},
                    )
                    .execute()
                )
            except Exception as exc:
                warnings.append(
                    "Account created, but Google Workspace license assignment failed: "
                    f"{_google_api_message(exc)}"
                )
        elif self.license_product_id or self.license_sku_id:
            warnings.append(
                "Google Workspace license assignment skipped: configure both "
                "license_product_id and license_sku_id"
            )

        return ProvisioningResult(
            confirmed=True,
            external_account_id=str(external_id),
            raw_status="created",
            warnings=tuple(warnings),
        )

    def deactivate_user(self, external_account_id: str) -> bool:
        try:
            response = (
                self._get_service()
                .users()
                .update(userKey=external_account_id, body={"suspended": True})
                .execute()
            )
            return bool(response.get("id")) and response.get("suspended") is True
        except Exception as exc:
            raise NetworkProviderError(
                f"Google Workspace deactivation failed: {type(exc).__name__}"
            ) from exc
