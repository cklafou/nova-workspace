# Witness prompt policy fixture
_Last updated: 2026-12-29 09:36:17_

This is the reviewed 2026-11-04 witness policy, rendered with synthetic records,
receipts, reasoning and image bytes. It contains no personal history.

The original ten SHA-256 fixtures all reproduce at Git commit `237d794297`
(2026-10-05). Later changes added voice/audio evidence distinctions and made
current request coverage binding, including after a correction. The hashes were
never updated. The November code migration itself preserved these prompt bytes.
This fixture retains those later policies; no runtime policy was reverted.

Ten cases cover absent/read budgets 3, 2, 1, 0, each with and without pixels.
Only the `READ BUDGET` line is removed, because a separate test checks its exact
text, placement and count. The complete remaining message objects, image labels,
receipts, policy and whitespace are compared. A mismatch produces a readable diff.
Separate assertions protect clock placement, cache-prefix stability, request
coverage, audio-stage distinctions and strict final verdict parsing.

On 2026-12-27 two rules were added on purpose. The auditor is told when no picture reached
Nova in the turn, and it checks that I, you, my and your point at the right person.

For an intentional policy change, review the source behavior and fixture diff
together, explain the change, and update this file. Do not auto-bless output during
tests. These are prompt-construction regressions, not model-quality certification.
