from pydantic import BaseModel, Field, field_validator


SAFE_CONFIGURATION_KEYS = {
    "domain",
    "customer_id",
    "admin_email",
    "tenant_id",
    "client_id",
    "credential_reference",
    "usage_location",
    "license_sku_ids",
    "license_product_id",
    "license_sku_id",
    "group_ids",
}
SECRET_CONFIGURATION_MARKERS = (
    "password",
    "secret",
    "private_key",
    "api_key",
    "token",
)


class ProviderCreate(BaseModel):
    provider_key: str = Field(pattern=r"^(google_workspace|microsoft365)$")
    display_name: str = Field(min_length=2, max_length=100)
    login_url: str | None = Field(default=None, max_length=500)
    credential_reference: str | None = Field(default=None, max_length=500)
    configuration: dict[str, str | int | bool] = Field(default_factory=dict)
    is_active: bool = True

    @field_validator("configuration")
    @classmethod
    def reject_secrets(cls, value: dict[str, str | int | bool]) -> dict[str, str | int | bool]:
        for key in value:
            lowered = key.lower()
            if lowered not in SAFE_CONFIGURATION_KEYS:
                raise ValueError(
                    f"Configuration key '{key}' is not allowed; use a secure credential reference"
                )
            if any(marker in lowered for marker in SECRET_CONFIGURATION_MARKERS):
                raise ValueError("Secrets must not be placed in configuration JSON")
        return value


class ProviderResponse(BaseModel):
    id: int
    provider_key: str
    display_name: str
    login_url: str | None
    credential_reference: str | None
    is_active: bool


class AvailabilityRequest(BaseModel):
    email_address: str = Field(max_length=320)


class ProvisionProviderRequest(BaseModel):
    provider_id: int = Field(gt=0)
    email_address: str = Field(max_length=320)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    display_name: str | None = Field(default=None, max_length=200)
    initial_password: str | None = Field(default=None, min_length=12, max_length=200)
