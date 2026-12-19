# Logger_Index.md -- Nova Logging Registry
_Auto-updated by nova_body/nova/runtime/logbook/log_writer.py_
_Last updated: 2026-12-19 12:38:26_

## Log Types and Locations

| Log Type | File | Location | Updated By |
|----------|------|----------|------------|
| Agent Actions | `actions.jsonl` | `logs/sessions/YYYY-MM-DD/` | `nova/senses/eyes.py`, `nova_motor/hands.py` |
| Agent Errors | `errors.jsonl` | `logs/sessions/YYYY-MM-DD/` | All agent tools on exception |
| Vision Events | `vision.jsonl` | `logs/sessions/YYYY-MM-DD/` | `nova/senses/vision.py` |
| Mentor Calls | `mentor.jsonl` | `logs/sessions/YYYY-MM-DD/` | (nova_advisor deleted Phase 0 — kept for log compatibility) |
| Nova Chat Thoughts | `nova_thoughts.jsonl` | `logs/sessions/YYYY-MM-DD/` | `nova_chat/clients/nova.py` |
| Chat Transcripts | `YYYY-MM-DD_HH-MM-SS_chat.jsonl` | `logs/chat_sessions/` | `nova_chat/session_manager.py` |
| Session Index | `sessions_index.json` | `logs/chat_sessions/` | `nova_chat/session_manager.py` |
| Persistent Errors | `errors.jsonl` | `logs/` | `nova/runtime/logbook/log_writer.py` fallback |

## Recent Session Logs

**2026-10-06:** `nova_thoughts.jsonl`
**2026-10-05:** `nova_thoughts.jsonl`
**2026-10-04:** `nova_thoughts.jsonl`
**2026-10-03:** `nova_thoughts.jsonl`
**2026-10-02:** `nova_thoughts.jsonl`

## Recent Chat Sessions

- `logs/chat_sessions/2026-10-04_15-04-03_chat.jsonl`
