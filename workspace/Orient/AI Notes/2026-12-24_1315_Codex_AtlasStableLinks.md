<!-- @nova: Record the live review and the log transport and moving link fixes in Atlas. -->
# Stable Atlas targets

**Summary** After 2026-12-24_1311_Codex_LiveAtlas.md, Claude found a request log could
displace the last source target. The desktop now holds links under the pointer or keyboard
focus and briefly keeps a requested version check visible.

## Did
- Excluded the log stream wrapper in workspace/general_tools/faces/nova_chat/atlas_trace.py.
  Ordinary functions named write still appear. The regression imports the real chat-only app
  in a child with temporary state, then creates a logger and writes a synthetic line.
- Updated workspace/general_tools/faces/observatory/atlas-live.js and its browser test to
  preserve the source selection across subsequent calls. Refreshed the generated guide.
- Restarted the chat-only launcher and worker again with Watcher still disabled.

## Why
When the application is imported before logging starts, the worker wraps the log stream.
Observing that wrapper can make a quiet system look busy and replace a source link mid-click.

## Verified
- 31 targeted Python tests and the new browser test passed. On the live host, routine reads
  produced no visible events over 12 seconds. The selected link survived five more seconds
  of requests. It opened api_version at line 3972 and the caller link opened line 3985.
- Live desktop and 390 px Chrome checks passed, including a round trip to Files. All 86
  startup fingerprints matched. No model, Watcher, remote phone session or public push.

## Open / next
The next full-body session is still the place to verify a real chat turn and idle cycle.

## For Claude
Your import-order reproduction led to both a worker regression and a browser regression.
