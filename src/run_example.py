import os

from infrai_client import InfraiClient
from magic_link_service import MagicLinkService, TenantInvite


def main() -> None:
    recipient = os.environ.get("MAGIC_LINK_RECIPIENT")
    if not recipient:
        raise ValueError("MAGIC_LINK_RECIPIENT is required")
    service = MagicLinkService(InfraiClient(), os.environ.get("MAGIC_LINK_SECRET", "local-demo-secret"))
    result = service.invite(
        TenantInvite("clinic-west", recipient, "Clinic admin"),
        "https://saas.example.test/sign-in",
    )
    print(f"sent message {result['message_id']} for user {result['user_id']}")
    print("The emailed link is single-use and expires after ten minutes.")


if __name__ == "__main__":
    main()
