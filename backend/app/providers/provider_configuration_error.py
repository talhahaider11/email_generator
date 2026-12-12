from app.providers.base import ProviderError


class ProviderConfigurationError(ProviderError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="provider_configuration_error", retryable=False)
