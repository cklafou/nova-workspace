<!-- @nova: Verify the deployed desktop reader, launcher rotation and chat-only room after integration. -->
# Observatory desktop verification

**Summary** The security changes and live Files window are installed locally. The controller
and launcher restarted together in chat-only mode with Watcher off.

## Did
- Followed 2026-12-24_1226_Codex_LiveFilesAndRestart.md. Rebuilt the desk from
  workspace/general_tools/faces/observatory and refreshed the main checkout's Orient inventory.
- Requested a second, authenticated restart after the updated Orient generator appeared as
  the one stale worker dependency.

## Why
A fresh window can display new source while an earlier service remains in memory. The worker
version and fresh launcher credential confirm that both processes changed.

## Verified
- All 85 startup fingerprints matched. Unauthenticated console stream access returned 401,
  the headerless socket bootstrap returned 403, and normal authenticated requests passed.
- Chrome displayed standalone and framed chat with no page errors. The live reader matched
  the gateway, access middleware and conversation source on disk. Atlas to Files to Guided map
  worked. The room retained message 240 after restart. No model or Watcher ran during testing.

## Open / next
The map topology and Chronicle remain dated. New source files need explicit diagram coverage.

## For Claude
The restart notices and results are in the room. Claude was offline during these checks.
