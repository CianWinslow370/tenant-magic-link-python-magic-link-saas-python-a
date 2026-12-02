import json
import os
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None,
                 transport: Callable[..., Any] | None = None):
        self.base_url = (base_url or os.environ.get("INFRAI_BASE_URL", "https://api.infrai.cc")).rstrip("/")
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.transport = transport or urlopen

    def request(self, method: str, path: str, body: dict[str, Any] | None = None,
                query: str = "") -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}{query}", data=payload, method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.transport(request, timeout=15) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                try:
                    envelope = json.loads(error.read().decode("utf-8"))
                except (ValueError, OSError):
                    if status == 429 and attempt < 2:
                        time.sleep(2**attempt)
                        continue
                    raise InfraiError("HTTP_ERROR", str(error), status) from error
            except URLError as error:
                raise InfraiError("TRANSPORT_ERROR", str(error), 0) from error
            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise InfraiError("RATE_LIMITED", "retry budget exhausted", 429)

    def create_user(self, email: str, name: str, idempotency_key: str) -> dict[str, Any]:
        return self.request("POST", "/v1/auth/user/create", {
            "email": email, "name": name, "idempotency_key": idempotency_key,
        })

    def send_email(self, to: str, subject: str, body: str) -> dict[str, Any]:
        return self.request("POST", "/v1/email/send", {"to": to, "subject": subject, "body": body})

    def create_session(self, user_id: str) -> dict[str, Any]:
        # canonical capability: auth.session.create
        return self.request("POST", "/v1/auth/session/create", {
            "user_id": user_id, "method": "magic_link", "require_mfa": False,
        })

    def revoke_session(self, session_id: str) -> dict[str, Any]:
        return self.request("POST", f"/v1/auth/session/revoke/{session_id}", {"session_id": session_id})
