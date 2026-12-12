"""Frontend authentication helpers."""

from app.api.client import ApiClient


def login(api: ApiClient, username: str, password: str) -> tuple[int, str | None, str]:
    status_code, payload = api.login(username, password)
    if status_code != 200:
        return status_code, None, api.error_message(status_code, payload)
    token = payload.get("access_token") if isinstance(payload, dict) else None
    if not token:
        return 502, None, "The backend did not return an access token."
    api.set_access_token(token)
    return 200, token, ""
