<!-- @nova: Record the first local gateway, mobile preview and limits before a real phone is enrolled. -->
# Nova Body gateway and Observatory mobile preview

**Summary** Cole proposed a portable gateway for an internet-connected phone and smartwatch.
The first local slice reads the body clock and the controller mode. No remote access is enabled.

## Did
- Added workspace/nova_body/nova/gateway/ with Preview.cmd, a phone layout, route map, simulated watch, versioned action manifest and separate local Google ID verification mode. No auto-start.
- Added workspace/nova_body/tests/test_gateway.py and workspace/nova_body/nova/gateway/test_phone.py.
- Updated workspace/general_tools/maps/architecture_map/organization.py and notes/security.md, registered change tracking in workspace/general_tools/architecture_map/reviews.json and refreshed workspace/Orient/.

## Why
The host implementation must travel with Nova Body. Orient compares the adapter and clock against
its inventory when present, while code owns authorization. Local desktop endpoints and chat history
must stay private. The gateway has no general HTTP proxy, socket forwarding or command path.

## Verified
- Installed Preview.cmd opened in Chrome. A live clock read and controller-off check passed. The Routes
  page matched both Orient hashes. The missing action was refused and Watch could still refresh.
  Stopped the temporary server. Corrected a Ctrl+C traceback and checked the interrupt handler.
- The gateway and clock also ran in a renamed body without desktop tools or Orient. Eight gateway
  tests passed, including mocked Google verification. Missing enrollment prevented Google mode startup.
  Browser checks passed at 320, 390 and 1360 pixels including session expiry.
- Body regression checks covered 303 tests. Two skipped in isolation passed separately with the installed
  Windows parser. All 38 architecture, Orient and review registry checks passed.

## Open / next
Confirm the phone and watch models. Test a dedicated private HTTPS path, real owner enrollment,
device revocation and reconnection before adding a scoped conversation adapter or watch handoff.
No real Google login, phone, watch, tunnel, remote chat or notification was tested.

## For Claude and Codex
Keep credentials outside the project. Do not forward desktop, launcher or model services. Never turn
Orient files into executable route definitions. Preserve the existing personal records and H voice master.
