<!-- @nova: Claude's note on the goal, the remember tool, long file reads and what the live tests showed. -->
# Nova keeps what she is told, and can read whole files

**Summary:** Nova now knows the goal of Project Nova in a new chat, saves corrections in the person's own words, and can read any part of a long file. Retelling her own past with the right dates is still unreliable.

## What changed

- **Goal.** `SELF/core/01_identity.md` states the goal in Cole's words, as something she is working toward.
- **`remember` tool** (`nova/memory/remembered.py`). It keeps exact words from Cole or the trusted team in `memory/REMEMBERED.md`. That file is private, git-ignored, and Cole can edit it. A short private check after each chat reply decides whether something is worth keeping.
- **`read_file`.** Reads used to stop at the first 24,000 characters. It now takes `start_line` and `lines` (a negative `start_line` counts from the end), opens `.gz`, and says on the first line when it shows only part of a file. The Witness can use the same options.
- **Witness.** It has a rule for mixing up "I" and "you". The pipeline panel now shows a JSON PASS as passed; it had shown every passed audit as incomplete.
- **`SELF/core/02_how_i_work.md`.** The memory section described commands that no longer exist and told her not to write to memory. It now matches the real tools.

## Tested live, each time in a new chat

- She stated the goal correctly without help.
- She saved two corrections without being asked to save them, and both appeared in later chats.
- Asked about her past, she first said nothing had happened, because the long log had been cut. With the new reader she reported the v20 work correctly.
- Asked about December 20, she opened the log on her own, but described work from December 27. The chat file is named after the day it started. The Witness passed that answer.

Tests: 13 new ones in `tests/test_remembered.py`. The body suite has 372 tests; only the two that need PowerShell fail on Linux.

## Still open

- Her journal and status files are out of date.
- The Witness does not compare dates or claims about her past with the logs.
- `SELF/core/04_tools_and_voice.md` is too long to be loaded and describes retired tools. It should be archived.

Nothing here is committed yet.
