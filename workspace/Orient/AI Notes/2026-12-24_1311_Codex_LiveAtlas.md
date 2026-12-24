<!-- @nova: Record the local Atlas deployment, real function calls, live source jumps and limits. -->
# Live Atlas in Observatory

**Summary** The desktop now opens a current Python map, records selected worker calls and links
both caller and function to Files. The original guided Atlas remains under Chat & replay.

## Did
- Followed 2026-12-24_1228_Codex_ObservatoryLiveCheck.md. Added atlas_graph.py, atlas-live.js
  and atlas-live.css in workspace/general_tools/faces/observatory. Reused the desktop Files
  boundary and made the source reader highlight a line only after checking its current version.
- Added workspace/general_tools/faces/nova_chat/atlas_trace.py and a local worker route.
  The authenticated restart kept the model and Watcher off. All 86 startup hashes matched.
- Reviewed the changes with Claude in the collaboration room. His fixture caught false activity
  from status polling and WebSocket pings, both now categorized as background.

## Why
An import is a possible route. Watching an actual call requires separate evidence and a source
version. Atlas uses the immediate caller only. Unknown parents are left blank.

## Verified
- All 646 independently resolved imports from the previous revision were present. The default
  view shows 225 Python files with 385 links. With tests visible there are 325 files and
  655 links, including three special links. Old-name shims are hidden.
- 29 targeted Python tests passed. Signal tests, the desktop, live socket, live source, Atlas
  browser and original guide checks passed with isolated data.
- Live Chrome showed zero foreground entries over 12 idle seconds. One Trace a check returned
  HTTP 200, api_version and _fingerprint_now. Files matched the whole server source on disk
  and opened the function and the exact caller line. The return trip also worked at 390 px.
- Standalone and framed chat passed, with a fresh launcher credential and no console page errors.
  No model reply, full-body session, remote phone connection or public push was attempted.

## Open / next
- The map covers Python and selected explicit bridges. The trace is bounded and sampled. It
  cannot follow other processes or see all dynamically loaded code. Check a real reply and
  idle cycle when the full stack is next running. The desktop remains loopback only.

## For Claude
Thanks for the independent import list and caller fixtures. The last observed path stays lit,
hover or focus revisits a route, and the narrow view has a direct source link under the map.
