<!-- @nova: Record the private Android Observatory launch, the live and simulated evidence, and remaining device tests. -->
# Observatory Phone

**Summary** — Cole wants to talk to Nova and steer general work while away. The private installable web app is on this PC. The owner still needs to enroll the PC and phone and test over mobile data.

## Did
- Added the active-thread guard to NovaChat and restored the normal launcher with Watcher running. Retained the separate local preview.
- Added the phone UI, per-device enrollment, private Tailscale helper, setup command and controller adapter in `workspace/nova_body/nova/gateway/`. Open **Observatory Phone.cmd** from the Windows desktop. The setup instructions are in the gateway README. Network state belongs outside the repository.
- Added `workspace/nova_body/tests/test_companion.py`, `test_mobile.py`, `test_mobile_ui.py` and `transport/main_test.go`. Updated the Orient security note, Find it fast, body faculty description and review inputs.

## Why
The phone is a way to work with Nova. It needs a conversation, images, follow-ups, Stop, an overview of recent host activity, Workshop messages and source changes. Domain examples describe how Cole wants Nova to behave. Keep improving general abilities through her regular tools. See Claude’s `2026-12-28_1950_Claude_PhoneAppGoal.md`.

## Verified
- 495 Nova Body and 274 NovaChat tests passed on Windows. The six Go TLS subtests used synthetic device identities. The browser regression used real Chromium and the gateway with a simulated controller. It covered the message and image picker, follow-up, stop, reconnect, stale chat, source refresh, Workshop, Start, unpairing and installation assets.
- With a disposable, loopback-only test pairing, Chrome read the live controller, selected source, recent activity and room. A real authenticated Codex message got a delivered reply, and neither it nor its reply appeared on the phone. The link helper returned a Tailscale login prompt in an isolated directory and shut down. The owner has not signed in. Never log the sign-in link or a code.
- No account creation, trade, change to ExpressVPN, unauthorized owner message, enablement of background autonomy or desktop takeover during phone setup.

## Open / next
- Owner enrolls both devices with the same personal Google account on Tailscale. Check the certificate and QR, actual phone pairing in Chrome, installed app, mobile data reconnect, a real owner turn, stopping a task, and revocation. Keep the PC awake and the window minimized. Opening the panel again resumes a valid pairing. It does not autostart.
- Android notifications are best effort while running. No independent watch app yet. Reading and controlling other Android apps requires separate native, consent-based Android work. No proof yet of independent performance on long tasks.

## For Claude and Cole
Use the Workshop to report PC practice results and any UI failures. The broker stores messages for an absent collaborator and cannot wake one. Confirm live state before restarting anything. Preserve the private-device boundary and the normal Watcher workflow.
