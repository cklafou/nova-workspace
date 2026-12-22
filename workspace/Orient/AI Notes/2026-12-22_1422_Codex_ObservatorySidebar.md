<!-- @nova: Record the Observatory sidebar, launcher changes and live local checks. -->
# Observatory sidebar and chat startup

**Summary** Clicking a sidebar tool now minimizes or restores it. The chat window offers separate controls to open NovaChat, start Nova and connect.

## Did
- In workspace/general_tools/faces/observatory/desk.html, desk.css and desk.js, added the edge arrow, sidebar settings and an optional hover overlay. The browser remembers both settings. Each visible tool can minimize independently. A covered window comes forward.
- In workspace/general_tools/faces/observatory/panels.js and desktop.py, exposed Start NovaChat immediately and routed the separate Start Nova action through the existing local controller. The offline page provides guidance and can connect to an existing chat.
- Updated README.md, catalogue.py, test_desk.py and test_live.py in that folder. Updated the Run and stop entry in workspace/general_tools/maps/architecture_map/orient.py.

## Why
Cole wants a second sidebar click to put a window away without losing his place and a visible start control inside the chat window.

## Verified
- The desktop, socket and signal suites passed, including click-only and hover modes, pinning, reload, split windows, draft retention and startup transitions. The guide passed at 320, 390, 1040 and 1360 pixels.
- On this PC, launched workspace/Observatory.cmd with NOVA_NO_WATCHER=1. In Chrome, tested the sidebar, started NovaChat, started Nova from compact chat, connected, minimized and restored with the connection intact, then disconnected. Full NovaChat accepted shutdown. Checked that all five test listeners were gone. No real message was sent. This run did not test publishing.
- After live testing, corrected the offline instructions, updated the sidebar labels on title bar double-click and reran the automated checks.

## Open / next
Open Observatory.cmd for the live controls. The standalone HTML cannot launch Windows processes. Hover to expand is off by default and works when the sidebar is collapsed.

## For Claude and Codex
The controller owns the service lifecycle. Preserve the separate launch and power actions. Keep unrelated personal records and other agents' notes outside this change.
