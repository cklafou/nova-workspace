<!-- @nova: Explain Nova access boundaries, identity and known exposure gaps. -->
_Last updated: 2026-12-29 02:11:16_
---
doc: OPERATIONS.md
order: 10
---
<!-- @nova: Orient note: Nova's security model and its known gaps, published in OPERATIONS.md. -->
## Security model

Nova's reach is intentional — Cole: *"My machine is her body. If she can't use it fully, she is
crippled."* Every control here is about **who can reach her from outside**, not what she may do
once awake. The principle is **guards and reversibility, never amputation.**

### Exposure today

Nova's own launcher-started services bind `127.0.0.1`: chat 8765 (`faces/nova_chat/server_runner.py`,
`faces/nova_chat/launch.py`, `launch/NovaLauncher.py`), the console/control hub 8799
(`faces/nova_console/hub.py`), model 8080 and witness 8081 (`nova_start.py`). None of these is reachable
from the network unless something on this machine forwards to it. This covers only those services: her VM
desktop viewer, the avatar preview and other programs on this PC have their own bindings.

### Observatory Phone

Open `nova_body/nova/gateway/Phone.cmd` to connect a personal Android device. The host helper
is a separate Tailscale node. Only its HTTPS listener on the private network can reach the
random loopback service with the per-run secret. It checks the server name, owner and device
identity for each request and refuses shared and tagged devices. The owner signs in with Google
through Tailscale. Certificate records disclose the DNS name. No desktop service is forwarded.

Pair with the eight-digit code on the PC. Five tries or ten minutes end the code. The server
binds one Secure, HttpOnly, SameSite Strict cookie to a device for up to 30 days. Another pairing
replaces it. Unlink on the PC if the phone is lost. The phone has Cole's authority through Nova,
including her normal tools. Keep it locked. Closing the panel ends access. The PC must stay awake.
Local dependencies and state stay under `%LOCALAPPDATA%/Nova/ObservatoryPhone` outside Git and Drive.

The gateway checks origin, capability and revision before writes. Stop remains available to a
paired owner during a discovery failure and targets only a matching mobile request. NovaChat
checks the active conversation at admission. Only correlated replies are returned. The phone
shows an aggregate verification warning and receives no audit reasons or rejected drafts. Phone
attachments become ordinary conversation inputs. The Workshop uses Cole's local identity.
Activity shows a limited projection of recent host receipts. Files uses the desktop reader's
source and privacy checks. These routes never forward a socket, raw desktop history or a shell.
The separate `Preview.cmd` and API-only Google verifier remain on loopback. The Orient comparison
covers the clock and preview routes only. It cannot grant permissions. See the
[gateway guide](../nova_body/nova/gateway/README.md) for enrollment, limitations and testing.

### Observatory files on 8767

The desk checks the local Host, Origin, forwarding headers and its per-process key before
serving the file list or source. The reader checks Git membership on every request and applies
the privacy guard, source directory and extension lists, file identity and size checks. Only
ordinary UTF-8 text up to 600,000 bytes is eligible. A missing Git index cannot authorize a read.
Live source includes uncommitted edits. Keep the desk on this PC and out of tunnels.
The reference HTML contains the dated guide and Observatory build sources. It never captures
the live list or newly read source.

Atlas uses the same page key and eligible tracked source boundary. Its desktop relay reads
only the fixed loopback worker. The worker checks for a local non-browser request with an
explicit Atlas header. It tracks selected function entries on Python 3.12+ only while a reader
is polling, with a seven-second grace period. The in-memory worker buffer holds up to 384
entries and expires with the observer. A second reader starts from the current position.
Atlas stores no call arguments, returns, file contents or conversation text in its history.
The worker excludes the log stream wrapper. HTTP access logs would otherwise generate their
own activity as Atlas and other local clients poll.
The desktop groups successful version checks and local reads by operation. Clear removes the
visible history. Other local programs on this PC are inside the trust boundary.

### The chat port, 8765 — `faces/nova_chat/chat_access.py::ChatAccess`

Loopback alone does not keep web pages out: a page open in a browser on this PC can call local ports.
`ChatAccess` runs before every route, for HTTP and WebSocket alike.

1. **Known addresses only.** One exact local `Host` on port 8765, a browser `Origin` equal to that
   address, and no cross-site fetch header or forwarding header → 403. Observatory (8767) may show the
   chat page in a frame and open the socket; it cannot call other routes.
2. **`/ws` needs a credential** that is new for each worker. The page, Observatory's server and local
   programs fetch it from `/api/local/ws-ticket`; no history is sent without it.

3. **Collaborator identity.** The local page can use the active saved Cowork Claude, GPT Astra
   or Codex profile. Native peers on the ticketed socket supply their own collaboration credential
   with an exact peer identity. A bare collaborator name in a native message grants no tools.
   Codex aliases Astra. Both Astra and Claude have every trusted capability. Visitor turns queue
   separately and the body enforces the admission flag through steering and recovery.
   Profiles on this local PC are a convenience for Cole, not isolation between operating-system users.

Local programs without an `Origin` are trusted, so the limits above stop web pages, not software running
as Cole. Omitting the speaker name on `/ws` still means the active user, normally Cole.

### Behind it: the remote gate — `faces/nova_chat/server.py::_auth_gate`

`ChatAccess` refuses remote addresses and forwarded requests first, so these rules are a second line.
The worker counts rejected nonlocal peers in memory without saving request content.
Phones need the separate mobile gateway.

1. **Loopback passes** (`_LOCAL_HOSTS`) — the owner, at the machine.
2. **Machine-level routes are loopback-only, token or not** (`_LOOPBACK_ONLY`: terminal, file
   inject/read/tree, bridge, LoRA, restart, eyes, sight, llama start/stop, voice, `/nova-message`) → 403.
   A stolen phone must not be a shell on the desktop.
3. **Bearer token** from `nova_body/memory/.auth_token`, sent as `Authorization: Bearer …`, or as
   `?token=` for `<img>`/EventSource (URL tokens leak into history and logs — prefer the header) → 401.
4. **Deny-by-default allow-list** (`_REMOTE_ALLOWED_PREFIXES`). `_REMOTE_READONLY` areas accept
   GET/HEAD only, and `..` or `//` are rejected before matching (`_remote_path_allowed`) → 403.
5. **Every remote request that gets this far is logged** to `nova_body/logs/access.jsonl`.

The gate's own tests caught three bugs worth never reintroducing: `"/"` on the allow-list matched every
path; `/api/queue` as a prefix also granted add/complete/cancel/delete; `/api/users/../etc` walked past
the list. Keep those regression cases.

### The launcher port, 8799 — `faces/nova_console/hub.py::_admitted`

1. **Nova's own programs only.** An exact local `Host`, and no `Origin`, cross-site fetch header or
   proxy header → 403. No browser page may call 8799; Nova Chat's page uses `/api/console` instead.
2. **A token for each launch** on logs, process IDs, shutdown, restart and Nova on/off → 401 without it.
   `faces/local_session.py` saves it outside the repository and Drive. Only `/health` and
   `GET /api/nova/status` work without it.

This does not protect against a program already running as Cole on this PC.

### Never tunnel a desktop service

**A tunnel that rewrites the request looks like Cole.** `ChatAccess` refuses a forwarded `Host` or a
forwarding header. A reverse proxy on this PC that sets `Host: 127.0.0.1:8765` and strips those headers
arrives as a trusted local program. Never point `cloudflared`, `tailscale serve` or another proxy at 8765
or 8799. The dedicated phone gateway terminates and authenticates remote requests.

### Collaboration room boundary

`faces/nova_chat/collaboration.py` validates its own local routes in addition to the outer gate:
loopback socket, literal local Host, same Origin, no forwarded headers, and JSON writes.
The UI speaks as Cole; Codex and Claude Cowork use separate local credentials, outside the
repository. Message payloads cannot choose their author. No CORS or public tunnel is enabled.

The room uses separate storage outside the project and never calls Nova chat, semantic memory,
runtime transcripts or autonomy ingestion. Existing mute does not offer this isolation. Nova's
trusted host tools remain capable of reading host files deliberately; the room promises exclusion
from automatic message/context routing, not a separate OS user or cryptographic secrecy from her.
The Cowork mounted-file adapter uses `Temp/collaboration` requests/replies, with explicit sync and
automatic-context exclusions. The existing mount capability is its authority; local filesystem
writers can impersonate that adapter, just as they could use local credentials. It always labels
its posts as Claude and cannot accept a payload claiming Cole or Codex. It does not copy tokens.
The outer chat gate runs first. The room checks its own participants separately.

### Conversation lifecycle boundary

`faces/nova_chat/lifecycle.py` shares the updater's loopback, literal Host, same-Origin, no-forwarding and
JSON-write checks. It proxies mode requests to the launcher hub. The hub's new mode POST routes
require direct loopback JSON requests without browser Origin or forwarding headers; browser clients
use the guarded chat route. Pending transitions reject new body operations over HTTP and WebSocket
and block updater mutations. The transport checks run separately. Quiesce is accepted only during a pending transition and must acknowledge drained
operations and saved session state before the owned worker is terminated.

Voice request IDs, reply links and run IDs are correlation fields, not authentication. They let
clients reject unrelated or stale output. ChatAccess checks the socket before delivery. Chat-only and lifecycle rejections may complete a correlated request without storing its
text in Nova's body. Request-scoped `stop` additionally matches the request ID to the exact originating
WebSocket; stale, invalid or another socket's IDs cannot select its work and never fall back to global
Stop. When several inputs have joined the same active body turn, an owned incorporated request ID
selects that shared run: explicit Stop can end the combined work, not merely retract that input.
Aligned continuation request/reply lists and input revisions preserve correlation; a foreign typed
entry with a null request ID cannot act as an acknowledged local voice request. These fields add no
authentication or cross-conversation authority. Final acknowledgement has `stopped`, the request ID
and `matched`; pending cleanup is explicitly `stop_pending`. This bounds cancellation ownership,
not who can connect or claim a speaker name.
A future remote voice gateway still needs the transport identity work above.

### Local audio controls

`faces/nova_chat/voice_control.py` exposes `/api/voice` only to direct loopback requests with a literal local
Host, matching browser Origin, no forwarding headers and JSON writes. This controls host audio devices;
remote chat access does not grant microphone activation through this API. Status probes never capture
or play audio. Explicit commands own one hidden worker, with cooperative Stop and a bounded owned-PID
tree fallback; runtime shutdown closes it. Device IDs live in detachable `_admin/voice_devices.json`.
The worker's speech transport still uses the existing WebSocket, whose identity limits are described
above; an audio-control route guard is not a replacement for transport authentication.

### Who is speaking — `nova/thinking/principals.py`

This lives in her body, not the server, because who someone is to her is part of how she thinks.
**Cole** is `owner`. **Claude** is `trusted`, with the same system permissions (Cole: *"I trust Claude
with my system security permissions already"*). **Astra** (chat name "GPT Astra") has had the same
`trusted` role since 2026-10-03 (Cole: *"give Astra's profile the same permissions yours has"*); a
name containing "claude" resolves to Claude and one containing the word "Astra" to Astra. A **Visitor** is `untrusted`: chat and history, nothing
else, each guest separately revocable (`revoke_visitor`, `revoke_all_visitors`; revoked entries are
marked, not deleted). **Unknown names resolve to untrusted**, and capabilities are deny-by-omission.
`validate_untrusted` defangs a tool-call fence in visitor speech instead of deleting it, so the attempt
stays visible. A display name is a *claim*: these roles are only as strong as the transport that
authenticates the speaker (see gap 2).

### Threats that need no tunnel

- **Prompt injection through what she reads** — files, web pages, images. Their text is data, but
  nothing mechanically enforces that; honesty training is not a control.
- **Excessive agency** — `run_command` is a full shell behind one catastrophe guard
  (`nova/acting/tool_router.py::_catastrophic`). That is deliberate. The controls are receipts and
  reversibility, so receipts have to be trustworthy (see *Configuration and evidence*).
- **Supply chain** — the body and chat pip dependencies are unpinned (the voice environment has its own
  version lock), and she can `pip install`.

### Secrets

Secrets may live in files; they must never leave in an upload. `.gitignore` and the Drive exclusions in
`upkeep/nova_sync/drive.py` must cover the same set, including `.auth_token` and `nova_users.json`.
`upkeep/code_health/audit_scripts.py::check_secret_exclusions` asserts that the two lists match.
