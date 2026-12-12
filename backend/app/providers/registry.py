from typing import Any

from app.providers.base import EmailProviderClient
from app.providers.google_workspace import GoogleWorkspaceProvider
from app.providers.microsoft365 import Microsoft365Provider


PROVIDER_CLASSES = {
    GoogleWorkspaceProvider.provider_key: GoogleWorkspaceProvider,
    Microsoft365Provider.provider_key: Microsoft365Provider,
}


def create_provider_client(
    provider_key: str,
    configuration: dict[str, Any] | None = None,
) -> EmailProviderClient:
    provider_class = PROVIDER_CLASSES.get(provider_key)
    if provider_class is None:
        from app.providers.provider_configuration_error import ProviderConfigurationError

        raise ProviderConfigurationError(
            f"Unsupported provider: {provider_key}"
        )
    return provider_class(configuration or {})
