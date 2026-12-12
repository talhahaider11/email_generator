from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AvailabilityResult:
    available: bool
    reason: str | None = None


@dataclass(frozen=True)
class ProvisioningResult:
    confirmed: bool
    external_account_id: str
    raw_status: str
    warnings: tuple[str, ...] = ()


class ProviderError(Exception):
    def __init__(self, message: str, *, code: str = "provider_error", retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


class AuthenticationError(ProviderError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="authentication_error", retryable=False)


class DuplicateAccountError(ProviderError):
    def __init__(self, email_address: str) -> None:
        super().__init__(f"Account already exists: {email_address}", code="duplicate_account", retryable=False)


class QuotaExceededError(ProviderError):
    def __init__(self, message: str = "Provider quota exceeded") -> None:
        super().__init__(message, code="quota_exceeded", retryable=True)


class NetworkProviderError(ProviderError):
    def __init__(self, message: str = "Provider network request failed") -> None:
        super().__init__(message, code="network_error", retryable=True)


class EmailProviderClient(ABC):
    provider_key: str

    @abstractmethod
    def check_availability(self, email_address: str) -> AvailabilityResult:
        raise NotImplementedError

    @abstractmethod
    def provision_user(
        self,
        *,
        email_address: str,
        display_name: str,
        first_name: str,
        last_name: str,
        initial_password: str | None = None,
    ) -> ProvisioningResult:
        raise NotImplementedError

    @abstractmethod
    def deactivate_user(self, external_account_id: str) -> bool:
        raise NotImplementedError
