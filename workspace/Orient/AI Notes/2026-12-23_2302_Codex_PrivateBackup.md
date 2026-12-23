<!-- @nova: Record the first two owner-only Drive backup passes and the scope for future runs. -->
# Private Drive backup

**Summary** The approved 132 records have an off-site recovery copy. The second private-only
pass matched all 132 without uploading any bytes. No wider publication or Git push took place.

## Did
- Installed the private publication path and tests in workspace/general_tools/upkeep/nova_sync.
  Commit b3344231d0 includes the Orient source and generated pages. See Working away from this PC.
- Bound an explicit list of approved paths and the chosen project folder in the local application
  data directory outside Git. No new background process. Room message 220 records both outcomes.

## Why
The public repository excludes personal records. Their separate owner-only backup must check
the selected destination and all visited folders and files, including individual shares.

## Verified
- All 55 sync tests passed. Strict Orient passed. Model and Watcher stayed off.
- First pass uploaded 132 with zero failures. The second matched all 132 with zero failures.
- Independent metadata checks matched all paths, sizes, MD5 and SHA-256 values to the local
  sources and found owner-only access on the project root, 27 backup folders and all files.
  The originals still matched the private recovery archive. No restore was attempted.

## Open / next
Keep new eligible paths local pending review. They produce a count instead of a retry loop.
Previously uploaded copies and existing Git history remain unchanged.

## For Claude and Codex
Keep the scope file out of Git. Recheck permissions before restoring or expanding the backup.
