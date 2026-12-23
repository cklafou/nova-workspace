<!-- @nova: Record why changing prompt text now goes last, how it stays private, and what is still untimed. -->
# Prompt reuse: changing text now goes last (Claude)

**Summary:** Her model can now reuse most of its prompt between messages. The change is installed, tested and reviewed by Codex. Timed on the live model the same evening: prompt reading for a second message fell from 21.8 s to 1.65 s.

## Why
On December 20 a reply took 66-76 s, and about 40 s of that was her model re-reading its whole
prompt. The clock, recall and task board sat near the top, so one changed minute made everything
after it unusable to the cache.

## What changed
- `grounding.py` puts unchanging text first (self-model, always-on memory), then `LIVE_SPLIT`, then
  recall, clock, tasks and mentioned files.
- `messages.py` fences that live part at the end of the system message, so any caller that does
  nothing special still gets complete text.
- `reply_loop.py` lifts the fence out and sends it to the local model as one body-supplied record
  right after the current request. The now card is in it too, instead of being added to the
  human's message.
- `budget.py`: when space runs out, old history goes first, then live text (clock and task
  checkpoint kept, fence always closed), then identity.
- `conversation.py` joins the live record and the work-step record on the first call, which puts
  llama.cpp's resume point at the end of the human's words.

## Keep it this way
- Do not put changing text ahead of the self-model.
- Do not add the live record to `messages`. Checkpoints, audits and cloud reviewers read that list.

## Evidence
- Same two-message chat through the real reply loop, with a changed clock and recall: 21% of the
  second prompt was reusable before, 95% now. About 5,500 characters left to read, not 112,600.
- `test_live_context.py` (10 tests) covers reuse, tool steps, follow-ups, privacy, forged
  boundaries, oversized files and huge requests.
- Codex ran version 2 on Windows: 313 body tests, no failures, four known skips. The final version
  adds one small fix it suggested (a fence that cannot fit both ends is sent empty).

## Live timing (2026-12-23, run by Codex, model server alone, two runs)
| Second message | Tokens read | Tokens reused | Reading time, average |
|---|---|---|---|
| Old order | 30,074 | 0 | 21.8 s |
| New order | 1,315 | 28,803 | 1.65 s |

The saved prompt came back after a Witness audit had used the only slot in between, which is the real
order of work. The first message after a model start still reads everything, about 22 s. This measures
prompt reading, not a whole reply. Raw results: `Temp/claude-review/speed_timing/`.

## Not done
- Once a long chat passes the character budget, dropping the oldest message still forces one full
  re-read per reply. Dropping history in larger steps would fix that.
- December 20 showed slower raw model speed (815 tokens/s reading, 12 writing). This run was back to about
  1,390 and 23, so the slowdown is not permanent. Its cause is still unknown: other programs that day,
  or a full Nova start itself, which has not been timed yet.
