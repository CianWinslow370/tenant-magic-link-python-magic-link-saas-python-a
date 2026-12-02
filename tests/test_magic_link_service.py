import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from magic_link_service import MagicLinkService, TenantInvite


class FakeClient:
    def __init__(self):
        self.revoked = []

    def create_user(self, email, name, idempotency_key):
        return {"ok": True, "data": {"user_id": "user-17"}}

    def send_email(self, to, subject, body):
        return {"ok": True, "data": {"message_id": "msg-17"}}

    def create_session(self, user_id):
        return {"ok": True, "data": {"session_id": "session-17"}}

    def revoke_session(self, session_id):
        self.revoked.append(session_id)


def test_invite_accepts_once_for_the_same_tenant():
    service = MagicLinkService(FakeClient(), "test-secret")
    sent = service.invite(TenantInvite("tenant-7", "a@example.test", "A"), "https://local.test/sign-in")
    token = sent["link"].split("token=", 1)[1]

    assert service.accept(token, "tenant-7") == {"tenant_id": "tenant-7", "session_id": "session-17"}
    try:
        service.accept(token, "tenant-7")
    except ValueError as error:
        assert "already used" in str(error)
    else:
        raise AssertionError("a magic link must be single-use")
