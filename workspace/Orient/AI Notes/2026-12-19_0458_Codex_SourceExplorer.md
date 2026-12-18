<!-- @nova: Describe the file explorer, test walkthroughs and limits of the offline code snapshot. -->
# Follow a Nova decision from a test to its implementation
**Summary** — The guide now connects a file's job to its inputs, important decisions, related tests and history. The private offline copy also includes the source reader.

## Did
- Updated workspace/Orient/Architecture/02 - Nova - Play offline.html with interactive diagrams, optional detailed explanations, a queue exercise, five historical pivots and 25 guided examples.
- Published the complete guide in place through Watcher under Nova - Welcome Back. The Git edition excludes the private source bundle, Drive links and media.

## Why
Cole wants a way to recover the reasoning behind changes and tell development checks apart from decisions Nova makes while running. The tests section explains what each check protects.

## Verified
- Checked all 739 map entries and 3,192 function and method outlines in offline Chrome. Checked the six original workflows, navigation, source links, search and narrow layouts.
- Verified all 587 decoded texts against source at 8edc2c3746. Of those, 535 had matching Drive exports. The reader can reproduce the extra line breaks in 291 exports. Checked both formats by SHA-256.
- Confirmed the private guide's Drive hash and unchanged sharing. No runtime changes or new runtime test run for this documentation update.

## Open / next
Source snapshots are pinned to the build. Refresh exports and verify them against the intended revision before the next rebuild. Static diagrams show the selected path. Runtime branches can differ.

## For Claude and Codex
Preserve the split between local Git documentation and the private guide. Keep personal state and the H master outside the rebuild. No GitHub publication while the public repository question remains open.
