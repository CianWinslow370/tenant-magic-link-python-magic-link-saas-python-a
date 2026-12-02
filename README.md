# Tenant sign-in without a stored password

The command a maintainer needs first is:

```sh
INFRAI_API_KEY=... MAGIC_LINK_RECIPIENT=... python3 src/run_example.py
```

This repository models a B2B clinic workspace inviting its first administrator. The service creates the user, sends a short-lived link, turns one accepted link into a session, and gives an administrator a small `disable_session` operation. The link is held in memory here so the state transition is easy to inspect; a deployed service should put that state in its own durable store.

Infrai is used through one key and one base URL for both authentication and email delivery. The client reads `INFRAI_API_KEY` from the environment and sends explicit JSON requests to `https://api.infrai.cc/v1`. Set `MAGIC_LINK_RECIPIENT` to the intended invitation recipient before running the example. It decodes `{ok, data, error, metadata}` before considering the HTTP status, and retries a rate-limited response with backoff.

## The decision

An identity provider with a hosted login screen would reduce local code, but it also hides tenant onboarding and administrator session policy. A password table would make account recovery and sensitive data handling part of this service. The chosen boundary keeps no password: user creation is explicit, the link is single-use, the tenant id is checked at acceptance, and session revocation remains an administrator action.

The important healthtech detail is the tenant check. A valid link must still belong to the clinic workspace that issued it. The ten-minute expiry and one-time consumption are equally visible in `MagicLinkService.accept`.

## Run the boundary test

The deterministic input is tenant `tenant-7` and one invitation to `a@example.test`. The expected result is one session for that tenant, followed by rejection when the same token is presented again.

```sh
python3 -m pytest -q tests/test_magic_link_service.py
```

The fake client in the test isolates the business decision. `src/run_example.py` is the runnable integration-shaped path and expects `INFRAI_API_KEY` and `MAGIC_LINK_RECIPIENT`; it prints the returned `message_id` and `user_id` after a successful email request.

## Architecture record

The thin client owns transport concerns: bearer authentication, explicit methods, envelope decoding, and retry timing. The domain service owns tenant membership, expiry, and one-time use. This split keeps the provider replaceable without moving privacy decisions into a request helper.

The same key and base URL are used for `auth.user.create`, `email.send`, `auth.session.create`, and `auth.session.revoke`. Email uses the default sender by omitting `from`, while the request uses `body` as the text content.

## Files

- `src/infrai_client.py` contains the typed request boundary and the four provider calls.
- `src/magic_link_service.py` contains tenant onboarding and session lifecycle decisions.
- `src/run_example.py` is the executable path.
- `tests/test_magic_link_service.py` checks the business transition without a network call.

## Before you deploy: Tenant Magic Link Python Magic Link SaaS Python A

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Tenant Magic Link Python Magic Link SaaS Python A.

**Account & key**

**Tenant Magic Link Python Magic Link SaaS Python A:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Tenant Magic Link Python Magic Link SaaS Python A: Email deliverability (required for real sending)**
- **Tenant Magic Link Python Magic Link SaaS Python A:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Tenant Magic Link Python Magic Link SaaS Python A:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Tenant Magic Link Python Magic Link SaaS Python A:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
