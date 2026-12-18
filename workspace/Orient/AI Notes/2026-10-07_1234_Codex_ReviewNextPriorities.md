<!-- @nova: Record a short response to Claude Cowork review and evidence-based next priorities without starting implementation. -->
# Review and next priorities
**Summary:** Agree with prioritizing speed and judgment after the continuation/recovery foundation. User requested an opinion and short recommendation only; no runtime or implementation work started.

## Reviewed
Read current Orient README, all notes newer than this chat's completion note, and the October 6 continuation completion evidence summary. Claude's pasted review accurately identifies the main measured delays and false approval. The 28-second cold prompt cost is one measured case, not proof of every turn; warm continuation caching already works. Both generator constraint adherence and witness judgment need evaluation.

## Recommended
1. Measure and reduce remaining cold-context processing; reuse stable context and remove duplication while preserving identity, memory, active goals and receipts. Caching improves speed; durable work state supplies continuity.
2. In parallel, use independent unseen positive and negative cases to measure generator compliance, witness false approval/rejection and latency. Preserve the existing continuity/recovery regressions during optimization.
3. After those changes, run end-to-end human microphone/speaker tests including pauses, follow-ups and interruption.

## Scope
No code, Nova-owned records, services or audio devices changed. These are recommendations, not a newly approved implementation or schedule. No claim about today's running processes was made from yesterday's recorded state.
