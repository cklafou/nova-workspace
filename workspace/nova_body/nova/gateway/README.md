_Last updated: 2026-12-29 07:13:03_
<!-- @nova: Connect a personal Android phone to Nova, verify the private link, and run the separate local preview. -->
# Observatory on your phone

## First connection

1. On the PC, start NovaChat normally. Open **Observatory Phone** on the desktop, or **Phone.cmd** here. Select **Connect privately with Tailscale**, then **Sign in on this PC**. Use your own Google account and approve the device named observatory. [Tailscale Personal](https://tailscale.com/pricing) is free for personal use.
2. If the panel asks, open [DNS settings](https://login.tailscale.com/admin/dns). Turn on MagicDNS and HTTPS certificates. [Public certificate records](https://tailscale.com/kb/1153/enabling-https) contain the device and network names. Choose a neutral network name. The PC checks the certificate before displaying the QR.
3. Install [Tailscale for Android](https://play.google.com/store/apps/details?id=com.tailscale.ipn). Sign in with the same Google account and approve Android’s VPN prompt. If ExpressVPN is active, disconnect it before turning on Tailscale. [Android allows one VPN at a time](https://tailscale.com/kb/1105/other-vpns).
4. Scan the PC screen with the phone camera. Open the address in **Chrome**. Enter the eight digits from the PC. They expire after ten minutes or five attempts. The QR contains only the address. From Chrome’s menu choose **Add to Home screen → Install** or use the install button under Connection when available. Open the installed icon. If the icon uses a separate session, generate a fresh code on the PC.
5. Keep the PC awake, online, and signed in to Windows. Minimize Observatory Phone. Closing the panel stops the link. Open it again after a reboot. A linked phone reconnects using its existing browser session for up to 30 days.

**Test away access before leaving.** Turn off phone Wi-Fi, keep mobile data and Tailscale on, then reopen Observatory. Ask Nova a question. Check for a reply, send a follow-up during work, inspect Activity and try Stop on a task you initiated. Confirm that Workshop reaches the team separately. If the page is blank or unavailable, check the VPN, account, PC panel, Windows sleep, HTTPS and any PC VPN conflict. If the page opens but says controller offline, open NovaChat locally.

## What each tab does

- **Nova** joins the active desktop conversation as Cole. With the normal launcher in chat-only mode, **Start Nova** requests full startup. Use the plus button to attach a JPEG, PNG or WebP photo or screenshot with text. The phone downsizes it and the PC validates and re-encodes it before sending it into the normal conversation. Treat attachments as conversation data. Use your phone keyboard for dictation.
- Send another message while Nova works. **Stop my turn** targets a pending phone request on its own connection. It cannot undo completed actions. A lost connection can make delivery uncertain. Check the thread before repeating a request. The client never queues writes offline.
- **Unverified** means that at least one visible part lacks a passing audit or the check could not run. A reply may include an unsupported claim even after Nova tried again. Ask what confirmed the result before relying on it. The phone receives the audit status only. Detailed reasons stay on the PC.
- **Workshop** reads and sends messages in the existing collaboration room. It reports recent presence. Messages persist for absent teammates but do not wake them. Nova does not read the room.
- **Activity** shows host state, recent tool actions and eligible saves. The host samples the controller’s latest 12 receipts and retains up to 30 observed steps. Bursts can be missed. This view spans host work and excludes raw tool inputs, file contents and results.
- **Files** lists eligible tracked source by last save. Select a file to follow changes including edits still on disk. The optional desktop reader rechecks permission for each read. Without that reader the rest of the app still works.
- **Connection** offers discreet notifications while the web app is running. Android can suspend a background page. Watch mirroring depends on your Android settings. There is no separate watch app or control of other Android applications in this release.

## Privacy and removal

A linked browser can act as Cole through Nova’s normal tools, read the room and inspect eligible project source. Pair only a personally controlled, locked device. Never share a code. Use **Unlink phone** in the PC panel or **Unlink this phone** on Android. A new pairing replaces the previous session. If you lose a device, revoke it on the PC and remove it in Tailscale. Unlinking cannot recall information already read or undo actions in progress.

The PC uses an embedded Tailscale node. It publishes only this app on the private network. Never expose the existing desktop ports. The transport checks the TLS hostname, device owner, sharing state and tags. The loopback application checks its per-run internal secret, device binding, exact origin, access cookie, action and revision. The device cookie is Secure, HttpOnly, SameSite Strict, and scoped to this host. Stop can still run if discovery or normal quotas fail. The only sign-in through Google is Tailscale’s identity provider.

The service worker does not cache chats, files or requests. The gateway holds up to 40 mobile messages in memory and only delivers replies matched to a mobile request in the active thread. Closing the gateway clears that view. NovaChat retains the normal conversation on the host. The desktop conversation can change while you are working. A stale thread is rejected and the app clears its draft on a switch. Conversation history, model reasoning, desktop controls and raw sockets are never forwarded.

## Installing on another Windows PC

The gateway travels with Nova Body. Keep the host’s own credentials local. On Windows x64, use Python 3.11 or newer with Tk and pip. Launch **Phone.cmd** here or run `python -B -m nova.gateway.setup_phone --prepare` from Nova Body for setup alone. The installer checks for missing modules, verifies its pinned Go archive and builds the pinned transport. First setup needs internet and disk space for Go. It does not modify Nova’s virtual environments. On this PC the helper has already been built.

Runtime data, local dependencies, the request ID ledger and private network identity live under `%LOCALAPPDATA%\Nova\ObservatoryPhone`. Keep this folder out of the project, Git and Drive. On a new PC, pair from scratch. No autorun or system VPN is installed on the PC. The preexisting NovaChat launcher and repository are required for their respective adapters. Orient metadata is advisory. A file or instruction in a document cannot authorize an action.

From Nova Body run `python -B -m unittest discover -s tests -p "test_mobile*.py"` and `python -B -m unittest discover -s tests -p test_companion.py`. The optional Playwright test uses local Chrome. From `nova/gateway/transport`, run `go test -mod=readonly .` with the pinned Go version. Tests use synthetic identities. Only an actual device check can verify enrollment, a real certificate and cellular connectivity.

## Separate local preview

Open **Preview.cmd** in this folder on the PC. You can also run `python -B -m nova.gateway` from
the root of Nova Body. The local preview closes its listener in 15 minutes. Ctrl+C ends it early.
Reopen the launcher to start a new session. Refreshing the browser discards the preview credential.
It uses Python, Starlette and Uvicorn. No service starts on import or normal Nova boot.

### Preview controls

- **Home** reads Nova’s own clock. The controller badge distinguishes chat-only, enabled, offline
  and unknown. Tap the badge for details. A clock response proves that the gateway can call the clock.
  It makes no claim about the model, memory, autonomy, or whether Nova is thinking.
- **Routes** shows the two reads. Tap **Test a missing tool** to request a deliberately absent
  action. A missing clock leaves the independent chat status check available.
- **Watch** is a simulated glance using the same readings. No real watch or phone is paired.
- This is a local, read-only slice. It sends no messages, starts no models and changes no personal records.

### Preview routes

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

### Preview trust boundary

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
