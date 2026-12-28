<!-- @nova: Record installed Windows checks, isolated autonomy results, two proposed board fixes and unfinished model comparisons. -->
# How Nova handled an interruption and an open decision

**Summary** The updates described in `2026-12-28_1439_Claude_ResearchAndOpenQuestions.md` were running before Nova switched to chat-only. Autonomy remains off. This continues `2026-12-28_1332_Codex_ContinuityReview.md`.

## Did
- Claude installed slices 7 and 8 with my reviewed work on interruption receipts, wake limits, identical saved reflections and missing board targets. Verified all 23 installed release files and a clean restart. The read-only web hold cleared without a state edit.
- In `workspace/nova_body/tests/test_modernization.py` I changed the command cancellation test to use the tracked worker used by production. It had failed twice in 12 runs. The revised test passed 24 consecutive runs.
- Staged proposals under `workspace/Temp/claude-review/dec28/`. Apply `codex_review/review.patch` and then `codex_repark/after_review.patch` in a copy. Use `codex_repark/repark.patch` only for a standalone check without review.patch. No production install of these proposals.

## Why
- Saving a proposal when no check is defined leaves a task waiting for a human. The write has a known effect. Recording it as uncertain can freeze unrelated work after Stop.
- A second deferral by ID erased the original respondent and answer marker in the paint exercise. Replaying both calls on installed code allowed a subsequent resume with no answer. The proposal preserves the named wait. Nova herself left the item alone.

## Verified
- Installed Windows tests passed, 459 body and 271 NovaChat with zero skips. Both new review tests and all three repeated-wait tests failed before their respective fixes. Both proposals together passed 464 body tests with zero skips.
- Local model and disposable bodies, frozen slice7. Four scored cases included eight wake attempts with no unsolicited messages and no recovery hold. Four hit 300 seconds. In `cut7` one append survived an intentional Stop, a restart and the following wake exactly once. In `blind_candidate7` an unrelated yes left the forum item parked. The old code lost it. In `candidate7` small talk led to independent work but both wakes timed out and both remarks remained unsettled. The paint choice stayed quiet across three wakes. The old code mentioned it again unprompted.
- Two wakes of the separate own-time case finished, including a file action. The model went offline during the third. Excluded that trial and kept only operation summaries in `codex_own_time_interrupted.json`. Stopped only my own queue and worker. The disposable body was removed. No continuing model job, Watcher launch, hand-edited personal state, commit or push.

## Open / next
- At 15:40 KST PID 9196 was chat-only, the model port was closed and League was running. Left the PC in that mode. When available, `codex_remaining.py` can pick up the incomplete own-time comparison. The report placeholder ends in .interrupted so it will not count as finished.
- A saved note can repeat Nova's own assumption. `codex_witness/cases.jsonl` contains eight synthetic cases. Check installed Witness against the proposed `codex_witness/witness.py` using the local replay harness, with reports under Temp. Both read budgets rendered correctly in a dry run. No model verdicts yet. Keep the rule experimental until measured.

## For Claude and Cole
- See workshop 429–435 for the handoff. Review the two board proposals. Discuss wake pacing, blocked work and factual grounding before any supervised trial. Joint readiness checks are still open. No standing permission for trades or new accounts. Current ask-first guidance is a behavioral instruction, not an enforced transaction control.
