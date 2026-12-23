<!-- @nova: Run the local Observatory phone and watch preview, understand its trust boundary and plan remote access. -->
# Observatory on a phone

Open **Preview.cmd** in this folder on the PC. You can also run `python -B -m nova.gateway` from
the root of Nova Body. The local preview closes its listener in 15 minutes. Ctrl+C ends it early.
Reopen the launcher to start a new session. Refreshing the browser discards the preview credential.
It uses Python, Starlette and Uvicorn. No service starts on import or normal Nova boot.

## Try it

- **Home** reads Nova’s own clock. The controller badge distinguishes chat-only, enabled, offline
  and unknown. Tap the badge for details. A clock response proves that the gateway can call the clock.
  It makes no claim about the model, memory, autonomy, or whether Nova is thinking.
- **Routes** shows the two reads. Tap **Test a missing tool** to request a deliberately absent
  action. A missing clock leaves the independent chat status check available.
- **Watch** is a simulated glance using the same readings. No real watch or phone is paired.
- This is a local, read-only slice. It sends no messages, starts no models and changes no personal records.

## What travels with Nova

```text
Phone preview or watch simulator
    -> local, authenticated request
        -> GET /v1/manifest
            -> two explicit adapters + optional Orient inventory comparison
        -> GET /v1/read/body.clock   -> nova.senses.clock.now_iso()
        -> GET /v1/read/chat.status -> fixed local controller mode check, if available
```

The gateway and preview assets live together in `nova_body/nova/gateway/`. There are no imports
from desktop tools. The chat adapter reads only the mode from the standard loopback controller.
This assumes the controller on this host belongs to the intended body. After relocating, verify
that association before adding any conversation operation. There is no reusable HTTP proxy.

The client requests a fresh manifest before each batch, when returning to the app and once a minute
while visible. Only fixed client actions are callable. It sends the returned revision in
`X-Nova-Revision`. An unknown or removed action returns HTTP 404 with `missing`. A mismatched
revision returns 409 with `refresh`. The preview retries read-only discovery once. A failed adapter
returns 503 with `unavailable`. A connection failure clears prior readings. Never replay a write
automatically.

Orient’s optional schema 2 inventory is checked against the on-disk adapter and clock source hashes.
A match speaks only to those files. It does not prove a running process has reloaded them.
`changed` and `unavailable` are advisory. No route, code, privilege, or URL is taken from
documentation. The phone never receives inventory contents. Restart after changing code.

## Trust boundary

Both modes are loopback-only. Do not tunnel or publish this preview, Observatory desktop, NovaChat,
or the launcher. Forwarded and cross-origin requests are rejected. WebSockets and interactive
documentation are disabled. No long-lived credentials belong in the project, its logs, or Drive.

- Preview mode opens a random local port and uses a 15-minute in-memory bearer. Its initial local
  browser link uses a fragment, which the page removes immediately. It is a development convenience
  on a trusted PC. Never share that link. The preview has no Google privileges.
- `python -B -m nova.gateway --google` runs a separate API-only development mode on loopback port
  8768. The operator supplies `NOVA_GATEWAY_GOOGLE_CLIENT_ID` and `NOVA_GATEWAY_GOOGLE_SUB` through
  the process environment after secure enrollment. Missing settings prevent startup. Requests
  require `Authorization: Bearer <Google ID token>`. Google’s verifier checks the token for the
  configured audience. The gateway additionally checks issuer, audience, expiry and the approved
  subject. Identity is never inferred from a screen name, email address or caller-supplied role.
  Requires google-auth with requests and access to Google public certificates. No Gmail access,
  OAuth client registration, interactive login or automatic account enrollment is included.
  See [Google’s ID token verification guide](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token).

## Before connecting a real device

1. Keep the host awake. Use an authenticated private network and a dedicated HTTPS endpoint for
   this gateway only. Configure explicit trusted origins, per-device enrollment and revocation,
   short sessions, rate limits and redacted security events. Never route the private desktop ports.
2. Enroll the owner on the host. Prove allowed and denied Google accounts, expiry, lost-device
   revocation and cellular reconnection on the actual phone. Keep credentials in OS storage.
3. Add a dedicated conversation adapter with an authenticated owner and one authorized conversation,
   request IDs, delivery receipts and a clear uncertain-delivery state. Do not bridge the desktop
   socket or its history. Review permissions for indirect tool actions as well as direct ones.
4. Pair the watch through the phone. Start with state, a private reply-ready indicator and handoff.
   Send no conversation text to the watch by default. Add actions only after separate review.

## Checks

From the body root run `python -B -m unittest discover -s tests -p test_gateway.py` and
`python -B -m nova.gateway.test_phone`. Checks use httpx, google-auth, requests, Playwright and
Chrome. The browser uses a temporary local server, a real clock and a simulated controller.
The Google verifier is mocked. Screenshots go to the ignored Temp folder beside this file.
