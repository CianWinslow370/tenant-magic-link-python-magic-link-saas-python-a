import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass

from infrai_client import InfraiClient


@dataclass(frozen=True)
class TenantInvite:
    tenant_id: str
    email: str
    name: str


class MagicLinkService:
    def __init__(self, client: InfraiClient, signing_secret: str):
        self.client = client
        self.signing_secret = signing_secret.encode("utf-8")
        self.pending: dict[str, tuple[str, str, float]] = {}

    def invite(self, invite: TenantInvite, link_base: str) -> dict[str, str]:
        user = self.client.create_user(invite.email, invite.name, secrets.token_hex(16))
        user_id = user["data"]["user_id"]
        nonce = secrets.token_urlsafe(18)
        expires = time.time() + 600
        digest = hmac.new(self.signing_secret, f"{user_id}:{nonce}".encode(), hashlib.sha256).hexdigest()
        self.pending[digest] = (user_id, invite.tenant_id, expires)
        link = f"{link_base}?token={digest}"
        email = self.client.send_email(invite.email, "Your secure sign-in link", f"Open {link}")
        return {"user_id": user_id, "message_id": email["data"]["message_id"], "link": link}

    def accept(self, token: str, tenant_id: str) -> dict[str, str]:
        record = self.pending.pop(token, None)
        if record is None:
            raise ValueError("invalid or already used link")
        user_id, expected_tenant, expires = record
        if expected_tenant != tenant_id or expires < time.time():
            raise ValueError("invalid or expired link")
        session = self.client.create_session(user_id)
        return {"tenant_id": tenant_id, "session_id": session["data"]["session_id"]}

    def disable_session(self, session_id: str) -> None:
        self.client.revoke_session(session_id)
