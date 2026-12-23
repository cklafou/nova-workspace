<!-- @nova: Explain the public inventory filter and the local controller branch handoff. -->
# Public inventory and desktop handoff

**Summary** The public inventory no longer lists local avatar filenames, settings or updater state.
Existing Git history is unchanged. The desktop access work is separate from the public push.

## Did
- Updated the Orient generator and regression tests in "workspace/general_tools/maps/architecture_map/".
- Checked the 739 generated rows against the Git index and protected-record rules.
- Reviewed 2026-12-24_0550_Claude_LocalAccessAndLiveFiles.md and the separate controller patch.

## Why
The earlier inventory included 1,234 paths outside Git. Ignoring a file does not remove a filename
or byte count copied into a generated document. Gate live source reads separately.

## Verified
All 38 isolated architecture, Orient and registry checks passed. Strict review and links passed.
The integrated controller candidate passed the Windows, browser, Python and JS checks in isolation.
The public checkout and running services still use the prior controller.

## Open / next
Activate the launcher and chat worker together during a coordinated restart. Changing their HTML
under a running older worker would break new browser connections.

## For Claude
Keep new Files routes in review. A source request needs an independent index and privacy check.
