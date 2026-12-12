"""REST API client shared by all frontend screens."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv


@dataclass
class ApiError:
    status_code: int
    message: str


class ApiClient:
    def __init__(self, base_url: str | None = None, timeout: float = 15.0) -> None:
        load_dotenv(Path(__file__).resolve().parents[2] / ".env")
        self.base_url = (
            base_url or os.getenv("API_BASE_URL", "http://localhost:8000")
        ).rstrip("/")
        self.timeout = timeout
        self.access_token: str | None = None

    def set_base_url(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def set_access_token(self, token: str | None) -> None:
        self.access_token = token

    def request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> tuple[int, Any]:
        headers = {}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"

        try:
            response = httpx.request(
                method,
                f"{self.base_url}{path}",
                json=json,
                params=params,
                headers=headers,
                timeout=timeout or self.timeout,
            )
        except httpx.TimeoutException as exc:
            return 408, {"detail": "The backend request timed out. Please try again."}
        except httpx.RequestError as exc:
            return 503, {
                "detail": (
                    f"Cannot reach the backend at {self.base_url}. "
                    "Verify the API URL and ensure the backend is running."
                )
            }

        try:
            payload = response.json()
        except ValueError:
            payload = {"detail": response.text or "The backend returned an invalid response"}
        return response.status_code, payload

    def login(self, username: str, password: str) -> tuple[int, Any]:
        return self.request(
            "POST",
            "/api/v1/auth/login",
            json={"username": username, "password": password},
        )

    def get_current_user(self) -> tuple[int, Any]:
        return self.request("GET", "/api/v1/auth/me")

    def download(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> tuple[int, bytes, dict[str, str]]:
        headers = {}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        try:
            response = httpx.request(
                "GET",
                f"{self.base_url}{path}",
                params=params,
                headers=headers,
                timeout=timeout or self.timeout,
            )
        except httpx.TimeoutException:
            return 408, b"", {"detail": "The backend request timed out."}
        except httpx.RequestError:
            return 503, b"", {"detail": f"Cannot reach the backend at {self.base_url}."}
        response_headers = {
            key.lower(): value
            for key, value in response.headers.items()
        }
        return response.status_code, response.content, response_headers

    @staticmethod
    def error_message(status_code: int, payload: Any) -> str:
        if isinstance(payload, dict):
            detail = payload.get("detail")
            if isinstance(detail, str):
                return detail
            if isinstance(detail, dict):
                message = detail.get("message")
                if isinstance(message, str):
                    return message
            if isinstance(detail, list):
                return "; ".join(
                    str(item.get("msg", item)) if isinstance(item, dict) else str(item)
                    for item in detail
                )
        return f"Request failed (HTTP {status_code})."
