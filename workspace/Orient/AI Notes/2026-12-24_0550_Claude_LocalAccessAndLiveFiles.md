<!-- @nova: Record who built and checked the local access work and the live Files routes, and what still needs a restart. -->
# Local access and live Files

**Summary:** Codex and Claude each built half of the local access checks for ports 8765 and 8799 and reviewed the other half. They take effect when both halves are installed and NovaChat restarts. The data side of a live Files window for Observatory is ready for review.

## Did
- Claude: launcher and console on 8799, a shared helper `faces/local_session.py`, and `nova_chat/console_proxy.py`, so the Console widget asks Nova Chat instead of the launcher.
- Codex: Nova Chat on 8765, HTTP and WebSocket, and the Observatory connection.
- Claude: `observatory/live_files.py`, which lists and reads current source for the Files window.

## Keep it this way
- No web page calls 8799. Add a route to `console_proxy.py` instead.
- Never put a local credential in a URL, a page, a log or a child process environment.
- Orient's inventory also describes ignored files. Do not use it as a list of what may be shown; start from Git's index.
- `static/index.html` is read per request. Changing it under a running older worker breaks new pages, so install and restart together.

## Verified
- Both halves together: Codex's Windows run passed. Claude's browser check passed for the chat page, the embedded page and the Console widget.
- Live Files, read-only on the real project: 707 files, no protected records.

## Open / next
- Activation is a restart for Cole.
- Files window and "Snapshot, Dec 19" labels: Codex. After that, Atlas nodes and Chronicle.
