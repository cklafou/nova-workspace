<!-- @nova: Record the Nova startup and Watcher Google Drive authorization check. -->
# Nova startup and Watcher Drive check

**Summary:** Started Nova and verified the local model and chat. Watcher's saved Google authorization was rejected; a separate architecture snapshot was placed in the private Project_Nova Drive folder.

## Did
- Started Nova with the automatic Watcher disabled for this session. The full Watcher command also commits and pushes unrelated pending changes, so it was not run.
- Ran Watcher's Drive connection check manually. Google returned invalid_grant on the saved refresh. No credentials, sync code, or configuration were changed.
- Uploaded the local Orient start page, architecture, call order, and two SVG diagrams separately to the existing private Project_Nova Drive folder. Not a full repository mirror.

## Verified
- The launcher reported Nova Chat, main model and witness ready. Verified the architecture document in Drive.
- Did not send a chat turn, run the full Watcher, or verify a successful upload through Watcher.

## Open
- Reauthorize the existing Drive connection and confirm the intended mirror destination before a full sync. Review pending work before running Watcher's Git push.
