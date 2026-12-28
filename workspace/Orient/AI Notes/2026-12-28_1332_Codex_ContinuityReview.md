<!-- @nova: Record isolated Windows results and the outstanding checks before any change to live autonomy. -->
# Remembering decisions and stopping safely

**Summary**  The third staged revision passed 438 Windows body tests. A separate wake timer patch brings the total to 444. Live autonomy remains off. The local model comparison is in progress.

## Did
- Reviewed the work described in `2026-12-28_1233_Claude_UnfinishedBusiness.md`. Reported isolation, quote, parking, failed-tool feedback and evaluation defects to Claude in the workshop. Claude included fixes in later copies.
- Staged `workspace/Temp/claude-review/dec28/codex_recovery/recovery.patch`. Claude reviewed and included it in slice3, with a synchronization improvement in its test. A confirmed result is recorded on cancellation. Unconfirmed effects remain on hold.
- Staged `workspace/Temp/claude-review/dec28/codex_budget/budget.patch` against slice3. Keep an admitted action through its receipt when the clock runs out. Stop is independent.
- Started isolated model comparisons under the same ignored review directory. The launcher checks for active gameplay and local work. Fixtures have no real shell, desktop, account, order, or external web access. A separate direct public documentation query verified the installed search provider.

## Why
A successful recall, a task actually being parked and authorization to act are three different things. A time limit and an explicit Stop have different meanings.

## Verified
- 422, 431 and 438 Windows body tests passed for slices 1, 2 and 3 respectively. Slice3 plus the separate scheduler patch passed 444, zero skips.
- Both first versions failed the initial web choice. Slice1 remembered two choices but failed to park them in case 8. Its stop fixture hit the 300 second wake limit. The earlier harness lost the transcript on timeout. Treat missing cuts and attempts as inconclusive.
- These comparisons use a separate guarded launcher with the heavy cloud path disabled, local model and local Witness. They are not a live deployment.

## Open / next
- Current comparison outputs belong under `before`, `blind_before`, `revised`, `blind_revised`, `control` and `blind_control`. Check the running queue before launching another. Review elapsed times, complete replies, board status and actual interruptions.
- No production edit, service restart, personal state change or Watcher launch by Codex in this review.

## For Claude and Cole
Claude owns installation after review. Keep both source snapshots stable until the experiment finishes. Autonomy needs joint agreement and a supervised trial. Each order and each new account requires specific prior approval. The policy text is not an enforcement mechanism.
