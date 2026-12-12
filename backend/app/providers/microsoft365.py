import os
from typing import Any
from urllib.parse import quote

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


def _graph_error_message(response: Any) -> str:
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    error = payload.get("error", {}) if isinstance(payload, dict) else {}
    if isinstance(error, dict):
        code = error.get("code")
        message = error.get("message")
        if code and message:
            return f"{code}: {message}"
        if message:
            return str(message)
    return f"Microsoft Graph returned HTTP {response.status_code}"


def _configured_values(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


class Microsoft365Provider(EmailProviderClient):
    provider_key = "microsoft365"

    def __init__(self, configuration: dict[str, Any]) -> None:
        self.tenant_id = str(
            configuration.get("tenant_id")
            or os.getenv("MS_TENANT_ID")
            or os.getenv("MICROSOFT_TENANT_ID")
            or ""
        )
        self.client_id = str(
            configuration.get("client_id")
            or os.getenv("MS_CLIENT_ID")
            or os.getenv("MICROSOFT_CLIENT_ID")
            or ""
        )
        self.client_secret = (
            os.getenv("MS_CLIENT_SECRET")
            or os.getenv("MICROSOFT_CLIENT_SECRET")
        )
        credential_reference = configuration.get("credential_reference")
        self.credential_reference = credential_reference
        self.domain = str(
            configuration.get("domain")
            or os.getenv("MS_DOMAIN")
            or ""
        )
        self.usage_location = str(
            configuration.get("usage_location")
            or os.getenv("MS_USAGE_LOCATION")
            or ""
        )
        self.license_sku_ids = _configured_values(
            str(
                configuration.get("license_sku_ids")
                or os.getenv("MS_LICENSE_SKU_IDS")
                or ""
            )
        )
        self.group_ids = _configured_values(
            str(
                configuration.get("group_ids")
                or os.getenv("MS_GROUP_IDS")
                or ""
            )
        )
        if not self.tenant_id or not self.client_id:
            raise AuthenticationError(
                "Set MS_TENANT_ID and MS_CLIENT_ID for Microsoft 365 provisioning"
            )
        if not self.client_secret and not self.credential_reference:
            raise AuthenticationError(
                "Set MS_CLIENT_SECRET or configure a secure credential_reference"
            )

    def _get_access_token(self) -> str:
        try:
            import msal
        except ImportError as exc:
            raise AuthenticationError("Microsoft MSAL package is not installed") from exc

        secret = self.client_secret
        if not secret and self.credential_reference:
            secret = os.getenv(str(self.credential_reference))
        if not secret:
            raise AuthenticationError(
                "Microsoft 365 client secret could not be resolved from MS_CLIENT_SECRET"
            )

        result = msal.ConfidentialClientApplication(
            self.client_id,
            authority=f"https://login.microsoftonline.com/{self.tenant_id}",
            client_credential=secret,
        ).acquire_token_for_client(
            scopes=["https://graph.microsoft.com/.default"]
        )
        if "access_token" not in result:
            raise AuthenticationError(
                "Microsoft 365 authentication failed: "
                f"{result.get('error_description', result.get('error', 'token request failed'))}"
            )
        return result["access_token"]

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._get_access_token()}",
            "Content-Type": "application/json",
        }

    def check_availability(self, email_address: str) -> AvailabilityResult:
        try:
            import requests
        except ImportError as exc:
            raise NetworkProviderError("Requests package is not installed") from exc

        try:
            response = requests.get(
                f"https://graph.microsoft.com/v1.0/users/{quote(email_address, safe='')}",
                headers=self._headers(),
                timeout=20,
            )
        except requests.RequestException as exc:
            raise NetworkProviderError(
                f"Microsoft 365 availability request failed: {exc}"
            ) from exc

        if response.status_code == 404:
            return AvailabilityResult(True)
        if response.status_code == 401:
            raise AuthenticationError(
                f"Microsoft 365 authentication failed: {_graph_error_message(response)}"
            )
        if response.status_code == 403:
            raise AuthenticationError(
                f"Microsoft 365 permission denied: {_graph_error_message(response)}"
            )
        if response.status_code == 429:
            raise QuotaExceededError(_graph_error_message(response))
        if 200 <= response.status_code < 300:
            return AvailabilityResult(False, "Email address is already assigned")
        raise NetworkProviderError(
            "Microsoft 365 availability check failed: "
            f"{_graph_error_message(response)}"
        )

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
                f"Email domain must match the configured Microsoft 365 domain {self.domain}"
            )
        availability = self.check_availability(email_address)
        if not availability.available:
            raise DuplicateAccountError(email_address)
        if initial_password is None:
            raise ProviderConfigurationError(
                "Microsoft 365 provisioning requires an initial password"
            )

        username = email_address.rsplit("@", 1)[0]
        body = {
            "accountEnabled": True,
            "displayName": display_name,
            "mailNickname": username,
            "userPrincipalName": email_address,
            "givenName": first_name,
            "surname": last_name,
            "passwordProfile": {
                "password": initial_password,
                "forceChangePasswordNextSignIn": True,
            },
        }
        if self.license_sku_ids and self.usage_location:
            body["usageLocation"] = self.usage_location
        try:
            import requests
            response = requests.post(
                "https://graph.microsoft.com/v1.0/users",
                headers=self._headers(),
                json=body,
                timeout=30,
            )
        except requests.RequestException as exc:
            raise NetworkProviderError(
                f"Microsoft 365 provisioning request failed: {exc}"
            ) from exc

        if response.status_code in (400, 409):
            detail = _graph_error_message(response)
            if (
                response.status_code == 409
                or "ObjectConflict" in detail
                or "already exists" in detail.lower()
            ):
                raise DuplicateAccountError(email_address)
            raise ProviderConfigurationError(
                f"Microsoft 365 rejected the provisioning request: {detail}"
            )
        if response.status_code == 401:
            raise AuthenticationError(
                f"Microsoft 365 authentication failed: {_graph_error_message(response)}"
            )
        if response.status_code == 403:
            raise AuthenticationError(
                "Microsoft 365 provisioning permission denied: "
                f"{_graph_error_message(response)}"
            )
        if response.status_code == 429:
            raise QuotaExceededError(_graph_error_message(response))
        if response.status_code not in (200, 201):
            raise NetworkProviderError(
                f"Microsoft 365 provisioning failed: {_graph_error_message(response)}"
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise NetworkProviderError(
                "Microsoft Graph created a response that did not contain valid JSON"
            ) from exc
        external_id = payload.get("id")
        if not external_id:
            raise NetworkProviderError(
                "Microsoft 365 returned no confirmed external account ID"
            )

        warnings: list[str] = []
        if self.license_sku_ids and not self.usage_location:
            warnings.append(
                "License assignment skipped: set MS_USAGE_LOCATION to a two-letter "
                "country/region code"
            )
        elif self.license_sku_ids:
            try:
                license_response = requests.post(
                    f"https://graph.microsoft.com/v1.0/users/{quote(str(external_id), safe='')}/assignLicense",
                    headers=self._headers(),
                    json={
                        "addLicenses": [
                            {"skuId": sku_id, "disabledPlans": []}
                            for sku_id in self.license_sku_ids
                        ],
                        "removeLicenses": [],
                    },
                    timeout=30,
                )
                if not 200 <= license_response.status_code < 300:
                    warnings.append(
                        "Account created, but license assignment failed: "
                        f"{_graph_error_message(license_response)}"
                    )
            except requests.RequestException as exc:
                warnings.append(
                    f"Account created, but license assignment request failed: {exc}"
                )

        for group_id in self.group_ids:
            try:
                group_response = requests.post(
                    "https://graph.microsoft.com/v1.0/groups/"
                    f"{quote(group_id, safe='')}/members/$ref",
                    headers=self._headers(),
                    json={
                        "@odata.id": (
                            "https://graph.microsoft.com/v1.0/directoryObjects/"
                            f"{quote(str(external_id), safe='')}"
                        )
                    },
                    timeout=30,
                )
                if not 200 <= group_response.status_code < 300:
                    warnings.append(
                        f"Account created, but group {group_id} assignment failed: "
                        f"{_graph_error_message(group_response)}"
                    )
            except requests.RequestException as exc:
                warnings.append(
                    f"Account created, but group {group_id} assignment request failed: {exc}"
                )

        return ProvisioningResult(
            confirmed=True,
            external_account_id=str(external_id),
            raw_status="created",
            warnings=tuple(warnings),
        )

    def deactivate_user(self, external_account_id: str) -> bool:
        try:
            import requests
            response = requests.patch(
                f"https://graph.microsoft.com/v1.0/users/{external_account_id}",
                headers=self._headers(),
                json={"accountEnabled": False},
                timeout=20,
            )
            return 200 <= response.status_code < 300
        except requests.RequestException as exc:
            raise NetworkProviderError(
                "Microsoft 365 deactivation request failed"
            ) from exc
