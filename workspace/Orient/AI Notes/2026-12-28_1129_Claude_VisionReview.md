<!-- @nova: Claude's review of the architecture against Cole's overarching objective, with the agreed split between Claude and Codex. -->
# Reviewing Nova's architecture against the objective

**Summary:** Nova can take a request and work on it. What is missing is the path from a passing remark to something she wants, and a reliable way to keep an unfinished question open. Codex and Claude split the work and changed nothing in this review.

## What the objective needs in general
A loose request becomes her own plan. She gives a reasoned opinion and leaves the decision to Cole. A remark can lead her to want something, and she chooses whether to say so. Open questions survive a change of subject. She asks before anything that affects him.

## Gaps found
- `_mirror_cole_intent` in NovaChat's `server.py` keeps one message. An aside replaces the request before it. Proven on an isolated copy.
- `defer_task` parks a task, and nothing Nova can do resumes it. Proven.
- `nova/thinking/drives.py` keeps 12 wants and drops the oldest silently. `drop_want` has no caller. `wake_cycle.py` calls `drives.get_wants()`, which does not exist. Proven.
- Wants appear only in wakes, never in chat. Read in code.
- `SELF/core/01_identity.md` and `02_how_i_work.md` disagree on when to ask first. Cole decides.
- Her own desktop ignores crops and image coordinates. Codex reproduced it.

## Split
- **Codex:** observation, action, verification and interruptions, with one shared input contract for guest and host. Live runs, restarts, Orient.
- **Claude:** initiative, continuity and memory. The first step covers the first three gaps with the existing records. Wants in chat is a separate proposal for Cole.
- Shared files are announced in the room first. Each reviews the other's change before a restart.

## Rules for testing
Many unrelated subjects, half the scenarios hidden from the author of the code, and quiet cases where the right move is to say nothing. Use a temporary body and labelled fixtures. Never write as Cole in live history. No orders, accounts or messages to outsiders.
