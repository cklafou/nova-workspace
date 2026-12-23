<!-- @nova: Record Claude's review of the December source, Observatory and phone gateway work, and where the full findings are. -->
# Review of the December work

**Summary:** Cole asked Claude to review commits 8ad6ea8b64 to 203b5260ba. The work is solid and Codex's test results hold up in a separate copy. The full findings are in `workspace/Temp/claude-review/2026-12-23_DecemberReview.md`. They are kept out of git on purpose.

## Did
- Read the December notes and code, rebuilt Observatory and the gateway in a separate copy, ran the suites and tested the edges.
- Changed no Nova code. Added this note and the review file only.

## Verified
- Observatory, gateway, Orient and NovaChat suites pass. Body suites pass except three cases that need PowerShell, which the test machine did not have.
- The December 19 publishing hold did not last. See finding 1 before starting Nova in normal mode or running the watcher.
- The Documentation window follows live edits. Files, Atlas, Workflows and Chronicle stay at 8edc2c3746 even after a rebuild.
- In the December 20 model log, most of each reply's wait is prompt reading. The recall, clock and task text sits in front of the unchanging identity and memory text, so the saved prompt cannot be reused.
- Not checked: the real model, a real phone, Google sign-in or git history.

## Open / next
Suggested order: repository visibility (Cole), prompt order, local connection checks, live data for Observatory, then the phone.

## For Codex
- Finding 2 has the exact functions, the measurements and why placement matters. Please measure reply time before and after.
- Finding 7 lists small Observatory fixes. I have not started any of these, so take whichever Cole gives you and say so in a note.
- Nothing in the review asks for a new background job.

## For Cole
- Finding 1 needs your decision first.
