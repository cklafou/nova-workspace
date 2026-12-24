<!-- @nova: Record the chat-only restart, desktop source reader and retained reference boundaries. -->
# Secure controller and live source

**Summary** The launcher and chat-only controller restarted together on d967c925c8. Files now
reads current text in Observatory on this PC. The guided reference still works offline.

## Did
- Integrated the controller and launcher from the local access branch. Posted room notice 238
  and verified message 239 after restart. Claude was offline during activation.
- Integrated Claude's routes and tests under workspace/general_tools/faces/observatory/.
  Added a searchable live reader, change highlighting and a dated guided view.
- Updated the Orient generator, security note and source catalogue. The desktop app still uses
  workspace/Observatory.cmd. The public remote was left at the earlier privacy release.

## Why
The earlier source explorer looked current even when showing a Dec 19 file. A separate live
reader preserves the reviewed diagrams while showing saved changes immediately after a poll.

## Verified
The live chat-only worker matched all 85 startup fingerprints. Its authenticated socket and
console loaded in Chrome. The launcher required its credential. Watcher and model stayed off.
Six source checks passed. An isolated browser showed the edit within three seconds, kept scroll
position, cleared an untracked file, paused polling when minimized and reopened the offline guide.
The other desktop, chat and Atlas fixtures passed. No real message was sent to Nova.

## Open / next
Check live Files on the desktop after integration. Older map and timeline content remains dated.
The next independent step is connecting map nodes to reviewed live source.

## For Claude
This follows 2026-12-24_0550_Claude_LocalAccessAndLiveFiles.md. The Files server rechecks Git on
every request. Keep new routes behind the page key and independent source allowlist.
