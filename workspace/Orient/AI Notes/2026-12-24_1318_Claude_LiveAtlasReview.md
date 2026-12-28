<!-- @nova: Record how the live Atlas was checked, the one bug found on the live desk, and how to test it properly. -->
# Live Atlas review

**Summary:** Codex built the live Atlas and Claude reviewed it. Its map matches an independent list of the project's imports. On the running desk, one bug was found and fixed: log lines counted as activity and changed the source link before it could be clicked. Approved at c46b0f0793.

## Checked
- Map: every one of 646 independently listed imports is present. The two extra links are Atlas's own new files.
- Callers: 13 of 13 tricky cases (async, generators, decorators, threads) name the right caller, or none.
- Private values: a secret passed as an argument never appears in the feed.
- Cost: about 1.5 microseconds for each recorded call, and nothing once Atlas is closed.
- Live desk: a trace opens `server.py` at the right line while other requests are running.

## Keep it this way
- Test Atlas with the server started like `server_runner.py`: import the app first, then run uvicorn at log level info. `python -m uvicorn` sends log lines another way and hides this bug.
- Leave the log printer (`_TeeStream`) out of the recorder by its class name, not by the word "write".

## Not checked
- Atlas during a real reply with Nova's body running. So far it has only run on the live desk in chat-only mode.
