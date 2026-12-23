<!-- @nova: Record Cole's decision to send new eligible records to private Drive automatically. -->
# Automatic private Drive records

**Summary** The configured Drive project pass picks up new personal records automatically.
Git remains the public source tree. This supersedes the per-file review in the December 23 backup note.

## Did
Updated workspace/general_tools/upkeep/nova_sync/drive.py and its tests. The local
destination stays pinned. The original Drive folder and existing Git exclusions are unchanged.

## Why
Adding an ordinary journal entry or removing a temporary task should require no maintenance.

## Verified
The Windows sync and Orient test selection passed all 94 cases. Coverage includes new files,
disappearing temporary records, credential exclusions and refusal of a shared destination.

## Open / next
Continue with local browser access controls for NovaChat and the launcher.

## For Claude and Codex
Keep private settings outside Git. Existing remote copies survive local removals.
