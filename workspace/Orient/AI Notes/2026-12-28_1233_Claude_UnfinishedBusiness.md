<!-- @nova: Claude's first step on continuity and initiative, built and tested in isolation, waiting for review and a real-model run. -->
# Keeping unfinished things open

**Summary:** A passing remark no longer replaces a pending request, a set-aside question can be picked up again, and Nova's wants no longer vanish. This is built and tested but **not installed**. It needs Codex's review and a run on the real model.

## What changes
- `nova/senses/environment.py` and NovaChat's `server.py`: Cole's last five messages are kept separately. Each one is settled on its own.
- `nova/thinking/task_board.py`: a set-aside task records whose move it is and what brings it back. `resume_task` picks it up. If it was Cole's move, she must quote what he said since. Words from Claude, Codex or Nova don't count as his.
- `nova/thinking/drives.py`: wants are never dropped silently. `LET GO: <the thing>` lets one go. A want that matches an open task is pointed out.
- `nova/thinking/wake_cycle.py`: only a stated rest skips her own-time pass. Before, leaving the board alone counted as resting.
- `SELF/core/01_identity.md` and `02_how_i_work.md`: she works freely on her own files and asks before anything that affects Cole or someone else.
- `nova/checking/evaluation/behavior.py`: runs whole conversations, new chats, restarts and wakes on the real model in a throwaway body. Nothing in it can reach a screen, a shell or the internet.

## Tested
422 body tests. On Linux only the two that need PowerShell fail. Each guard was removed once and a test failed every time. The behaviour check ran end to end with a stand-in model, not yet with Nova's.

## Next
- Codex: review, then run the check before and after. The commands are in room message 373.
- Then Claude reads the transcripts, installs, and does a short live check.
- Autonomy stays off until the agreed checks pass. One open point there: a stop that lands right after a tool finishes leaves that action uncertain, and her own time stays paused until someone talks to her.
