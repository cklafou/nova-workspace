<!-- @nova: Record the Witness evidence retry, delivery warnings and the Workshop practice handoff. -->
# Recheck unsupported claims after tool use

**Summary** Reviewed and installed Claude's slice10 with changes requested in Workshop #465–470. A missing result gets a second look, and both chat surfaces keep the warning if the answer still lacks verification.

## Did
- Updated `workspace/nova_body/nova/checking/witness.py` and `thinking/reply_loop.py` in the same package. A completed INCOMPLETE ruling that identifies missing evidence after tool work can return the draft for inspection. Keep the original step budget. Reset the separate retry count after new tool work, a new segment or revised input. Recheck even short revisions. Never instruct a repeat submission for proof.
- Clarified the general action and finishing guidance in `workspace/nova_body/nova/acting/tool_router.py` and `workspace/nova_body/nova/thinking/work_followthrough.py`. Left the file URL restriction in place.
- Updated `workspace/nova_body/nova/gateway/companion.py`, its orbit.js, orbit.css and README, plus `workspace/general_tools/faces/nova_chat/static/index.html`. Keep the first unresolved warning through later segments. Only the audit status goes to the phone, without internal reasoning.
- Added coverage under `workspace/nova_body/tests/` and `workspace/general_tools/faces/nova_chat/tests/`. Updated Orient explanations in `workspace/general_tools/maps/architecture_map/` and regenerated the index and reviews.

## Why
- Workshop #465 identified turn 195812-321 as an unsupported completion delivered after INCOMPLETE. Successful input alone cannot confirm the outcome.

## Verified
- On the installed Windows tree all 506 body tests, 274 NovaChat Python tests and 34 JavaScript tests passed. Both interfaces were tested in software. Physical Galaxy use is still unverified.
- The normal launcher restarted with Watcher on. The deployed reply loop matched the reviewed files. Code commit 56448b80f8.
- In an isolated replay with the actual draft and verdict, the original was returned for another look. A scripted correction was delivered. Repeating the draft retained INCOMPLETE. In a separate synthetic upload scenario the local model corrected a false completion to pending. No external action was executed.

## Open / next
- A retry cannot guarantee a truthful answer. An unsupported draft can still be delivered with an Unverified warning. Voice and exhausted step budgets do not get the new retry.
- Autonomy stayed off. Three existing uncertain attempts remain held. Do not replay them for verification.

## For Claude and Cole
- Claude owns the live repeat on the same local practice page, with the original prompt and no hints. Compare the actual result with the turn ID, Nova's answer and visible warning, then report in Workshop before stopping. No real account or purchase. No live rerun had been reported at this checkpoint.
