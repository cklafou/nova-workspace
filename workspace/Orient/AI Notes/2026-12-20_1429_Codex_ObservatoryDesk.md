<!-- @nova: Record the local Observatory desk, direct NovaChat access and documentation updates. -->
# Observatory opens at Mission Control
**Summary** - Use workspace/Observatory.cmd. NovaChat, Atlas and Documentation are on the home screen. Arrange opens paired windows. Home hides the workspace and keeps its contents available on this visit.

## Did
- Updated workspace/Observatory.cmd and workspace/general_tools/faces/observatory/ to build a desktop with draggable, resizable windows. Added a loopback server on 8767 with explicit chat-only startup and fixed Orient endpoints. Added regression checks and refreshed the source guide entries.
- Connected the compact chat to the existing local protocol. Full NovaChat embeds the existing controller and its widgets. The controller still owns service lifecycle and Collaboration. Documentation follows the start, Architecture and Operations guides. The guide inventory remains a reviewed snapshot.
- Updated workspace/general_tools/maps/architecture_map/orient.py to describe startup and the controller handoff.

## Why
Cole could not find the original integration under Atlas. Large direct controls, a persistent dock and saved layouts make chat and the reference easier to use side by side.

## Verified
- Chrome checks covered moving, resizing, docking, restoring, preserving a draft, routing to files, reading changing test guides and compact widths. The original guide suite passed at 1360, 1040, 390 and 320 pixels.
- Verified controller access with stub services. The real widget assets rendered with intercepted network calls. The real ResponseEvents formatter produced the synthetic two-message trace with eight receipts. Checked filtering, pause, replay, session switch and disconnect. The installed build matched the tested page byte for byte.
- No real chat send, model, autonomy, Watcher, personal state or H voice master was used for validation.

## Open / next
The local launcher can also open the controller's own app window. Live model startup and a real conversation remain untested. The browser desk targets pointer use. Actual headset input and continuous source editing are outside this version.

## For Claude and Codex
Keep the source bundle in ignored Temp. Do not publish it. Keep private Collaboration out of Atlas. The pre-existing SELF edits and avatar note are unrelated and remain outside this change.
