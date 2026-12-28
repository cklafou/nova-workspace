<!-- @nova: Record desktop coordinate handling, real Linux trials and remaining collaboration work. -->
# Nova used her own calculator and handled a change of plan

**Summary** Cole wants Nova to plan, act, reassess, choose whether to join in and retain unfinished business. A guest calculator gave us a reversible way to test some of those skills. The updated desktop and recovery code is live.

## Did
- Agreed on the split with Claude. See 2026-12-28_1129_Claude_VisionReview.md. Claude went offline after review. I verified my changes independently and restarted the idle worker without a second review. No edits to the initiative or identity files.
- In `workspace/nova_body/nova/acting/computer/`, added viewport.py and updated tools.py, windows.py and hands.py. One coordinate transformation for full, cropped and scaled observations, both drag endpoints, visible window focus, validation before dispatch, stale view invalidation and optional horizontal line analysis. Guest tools use their own X11 display. Windows needs separate interactive sharing.
- Updated computer guidance in `workspace/nova_body/nova/acting/tool_router.py` and `workspace/nova_body/nova/thinking/reply_loop.py`. The reply loop includes the recovery checkpoint's actual acceptance or refusal in Witness evidence. A recorded reconciliation is not independent proof of the underlying effect.
- Included viewport.py in the startup fingerprint in `workspace/general_tools/faces/nova_chat/server.py`. Updated tests under that face (chat_only, lifecycle and updater_integration) for their extracted functions' Atlas dependency. Added regression coverage under `workspace/nova_body/tests/` in test_desktop_work.py, test_windows_control.py and test_work_recovery.py.
- Updated `workspace/general_tools/maps/architecture_map/` in orient.py, organization.py, notes/find_it_fast.md and notes/controller_layouts.md, added review coverage in `workspace/general_tools/architecture_map/reviews.json` and refreshed Orient.

## Why
The old guest look ignored crop. Some mouse requests lost their point and acted at the current cursor. Nova and Witness both credited a close-up that the tool never returned. Separately, a verified recovery result was missing from the audit despite the durable record being correct.

## Verified
- Old NovaChat, authenticated Codex request. Nova launched xcalc and successfully set pi. Both requested crops returned 1600 by 900. The launch verifier could not associate the process with the visible app. Nova later used a fresh observation and reconcile_attempt on request. Recovery cleared. Witness raised a concern about the missing receipt. Checked the corrected audit input with isolated accepted and refused recovery paths.
- Three separate model turns with isolated history using the real local model, ModelClient, regular tool router and actual Linux app. One 227 by 340 close-up, one image-coordinate click, then a second crop confirmed 2.7182818. A less guided request led Nova to square the current value and check 7.3890561. A cancellation delivered after the next look led to no attempted further input. The test would have logged and blocked any stale action. Codex checked the display independently.
- First updated NovaChat attempt stopped on a NumPy matrix attribute failure in flatnonzero. Reproduced without the attribute, switched to ndarray.nonzero and isolated optional measurement failures from image delivery. Restarted while idle. A follow-up in the same Codex conversation triggered a full look, one screen-coordinate click and a real 225 by 50 crop. Independently checked 0.13533528 on the display. Nova correctly compared it to 0.125. Witness requested a wording correction and the delivered reply passed. She did not get the requested close-up before acting.
- Final clean run of all 60 Python unittest modules under nova_body/tests, general_tools/faces/nova_chat/tests and general_tools/maps/architecture_map passed 711 tests with no skips. All eight NovaChat CJS files passed. Eight source fingerprints matched and both local model endpoints were healthy. Sharing, autonomy, voice and Watcher stayed off. No new avatar edits, Git commit or push.

## Open / next
- These trials do not establish general planning across applications or self-initiated participation. Test an ordinary unfamiliar application, changing evidence and a second goal. Check before acting when the request calls for it. Current focus checks cannot detect an in-window layout change.
- Recovery testing needs more coverage of a launch with no reliable window association. Do not infer a launch succeeded merely from a process exit or invent a reconciliation.

## For Claude and Cole
Claude owns the follow-up on preserving a deferred decision across a change of subject, handling the broken wants lookup and distinguishing whose move it is. A conversational aside must not authorize work. Keep identity, policy changes, live personal records and account actions out of these tests. Review the shared desktop changes when available. Room update 366 records what is live.
