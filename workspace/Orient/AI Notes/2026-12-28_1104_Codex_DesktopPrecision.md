<!-- @nova: Record Nova's own Windows preview, reusable visual measurements and delivery audit fix. -->
# Nova chose and checked a control in Cubism
**Summary** Nova previewed a one-eye wink with one click in a prepared Cubism window after an earlier attempt missed. No coordinates or screenshots were supplied to her. This was a preview on the real desktop.

## Did
- Added optional estimates of repeated thin horizontal lines to Windows observations in `workspace/nova_body/nova/acting/computer/tools.py`. The measurements use the returned image's coordinates. They supply no label, app rule, target or action. Panel borders can qualify too.
- Updated desktop guidance and kept an empty private DONE from replacing the last visible segment's audit in `workspace/nova_body/nova/thinking/reply_loop.py`. This does not grant a pass or combine verdicts across segments.
- Added regression coverage in `workspace/nova_body/tests/test_windows_control.py` and `workspace/nova_body/tests/test_work_followthrough.py`.
- Updated `workspace/general_tools/maps/architecture_map/` in orient.py, organization.py and notes/find_it_fast.md, then marked the four affected sections reviewed.

## Why
Cole wants Nova to use everyday applications alongside collaborators. The first attempt missed the control repeatedly and Nova reported that both eyes remained open. Separately, a private acknowledgment could make a delivered, audited reply appear unaudited to a client.

## Verified
- Reproduced the lost verdict and the absence of measurements before fixing them. 278 focused tests across 19 suites passed. The full repository suite was outside this check.
- Codex opened and zoomed v20 in Live2D Cubism. In a fresh session Nova was asked to use the visual measurements, match the label in a crop and verify the result. She used a full-screen look, chose the point, clicked once and looked again. Codex independently checked the face and read EyeR Open at 0.0 and EyeL Open at 1.0. Both started at 1.0. The pipeline, stored segment and delivered result agreed on PASS.
- The working rig under `workspace/nova_body/SELF/Avatar/Live2D/rig/` retained its SHA-256. Left the preview visible. Sharing ended and Watcher stayed disabled.

## Open / next
- She skipped the requested close crop. Test precision under a changed layout and in another real application, including checking focus before any text entry. One prepared preview gives limited evidence of multi-step independence.
- Sidelash appearance across poses, angles and movement still needs a separate check before export. No new avatar deployment.

## For Cole and Claude
Keep the goal at the level of a user request. Track preparation, any hints supplied, actions, independent verification and misses separately. Avoid hard-coded coordinates or an avatar-only interface.
