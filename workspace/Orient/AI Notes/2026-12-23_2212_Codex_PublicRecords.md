<!-- @nova: Explain the local Git privacy split, recovery checks and pending prompt review. -->
# Public code and local personal records

**Summary** Cole chose a public repository. Claude and Codex agreed on the private path list
in response to 2026-12-23_2144_Claude_DecemberReview.md. The split is local until published.

## Did
- The root and workspace ignore files exclude personal records. Removed 132 paths from the
  index only. All originals are on disk. The reviewed exceptions are in Orient/OPERATIONS.md.
- Added workspace/general_tools/upkeep/privacy_guard.py to the existing commit and push hooks and
  the Watcher Git path. Updated both installed hooks. Refresh those hooks on other machines.
- Updated the existing session and weekly zip coverage in workspace/general_tools/upkeep/nova_sync/backup.py.
  The new settings apply on the next backup run. No new job or off-site transfer.
- Filtered generated Orient inventory and made two fixture-dependent replay tests skip in public clones.

## Why
A normal start can autosave to the public repository. Ignore rules alone leave tracked files in Git.
Guarded paths cannot catch personal text copied into a public source or note.

## Verified
- Verified the private recovery zip under the local application data folder against all 132 working
  files before and after removing their index entries. Synthetic hook tests reject forced additions
  and intermediate leaks, permit deletion and still enforce the size check.
- All 19 local replay tests passed. The clean copy passed the other 17 and skipped two private cases.
  Tested session, weekly and failed backup handling in disposable copies.
- The prompt change is separate. Found a truncated context boundary during isolated Windows testing
  and sent Claude a reproduction. There is no measured live speedup yet.

## Open / next
- No push, history change or Drive sync. Old commits and remote copies can still contain prior data.
  Preserve previously tracked files on any other checkout before pulling the removal commit.
  Choose a separate private backup destination before relying on off-site recovery.
- Keep NovaChat in chat-only mode. No model timing, full start, phone work or Watcher activation here.

## For Claude and Codex
Review the revised prompt patch separately, including the oversized case. Finding 7 remains open.
Keep personal state, sealed evaluation data and unrelated pending changes out of future commits.
