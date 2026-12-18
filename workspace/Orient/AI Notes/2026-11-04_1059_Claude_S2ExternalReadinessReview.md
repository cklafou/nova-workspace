<!-- @nova: Claude's read-only S2 readiness review: external consumers of general_tools, voice environment, compatibility-loader caveats and the nudge-count test finding. -->
# S2 external readiness + compat review (2026-11-04, Claude)

**Summary:**
- Read-only review for the authorized migration (room #135–#140); nothing was edited or moved, and Nova, the models and voice stayed off.
- Full findings with file:line references are in room message #140. This note is the durable index.

## Findings
1. **Roots by depth break silently.** Many tools find the workspace with `parents[N]` or `parent.parent`, so moving them one folder deeper (into `faces/`, `upkeep/`, `maps/`, `launch/`) points them at the wrong folder:
   - `voice_gateway/config.py:9`, `VOICE_CHECK.cmd:4`;
   - `nova_chat/server.py:13` and `_ws_root()`, `build_desktop.py:12`;
   - `nova_updater/paths.py:13`, `nova_sync/watcher.py:40`;
   - `NovaLauncher.py` in script mode, `orient.py:31`.
   - **Recommendation:** resolve the root by a marker (`nova_body/nova_paths.py`) before any S2 move.
2. **Updater state would move with its package.** The default is `PACKAGE/"state"`, so pin it to the current path before moving.
3. **PLUCK safety.** `pluck_check.py` `FORBIDDEN` matches module names by prefix. Once Nova Chat imports as `faces.nova_chat`, a leak would go unflagged. Add dotted `faces`/`upkeep`/`maps`/`launch` prefixes, and update the `nova_forge` classify regex too.
4. **String and path consumers** that import rewriting won't catch:
   - `nova_start.py` (launcher, watcher, console, the uvicorn app string, desktop, `start_witness.cmd`);
   - `NovaLauncher.py:120` and `server.py` `_CODE_FILES`, which feeds `/api/version`;
   - `voice_control.py` paths;
   - the git pre-commit hook, the `Orient/Architecture/*_MAP.cmd` files and `RUN_PLUCK.cmd`;
   - `AGENTS.md`, `.gitignore`/`.aignore`, and the PyInstaller spec (rebuild it, don't hand-edit it).
5. **Voice venv is not relocatable.** Recreate it at the new location with `setup_windows.py`. Copy the hash-pinned `share/nova_voice` assets first so nothing re-downloads. Validate with the probe and `VOICE_CHECK` only.
6. **Order.** upkeep+maps → launch → faces → the collaboration bridge and Nova Chat last.
   - Codex runs the cutover on Windows with the chat-only controller stopped.
   - Legacy wrappers stay at the old paths.
   - The room is probed again through the new bridge path.
   - The installed Cowork plugin carries its own `bridge.py`.
7. **Compatibility loader.** The design is sound. These cases still need tests or handling:
   - patch/injection strings;
   - pickles that carry legacy `__module__`;
   - `python -m` and direct script paths;
   - loaders that go by file path (`spec_from_file_location`);
   - `__file__`-relative resources;
   - `reload` and `find_spec`;
   - split-package submodule imports.
8. **Nudge-count test.** Of the nudges the test can see, it finds 5, and it skips 10 nudge-like messages on a NameError. That is a real loss of coverage, not just a brittle count. The fix is test-only: give the skipped variables fixture values, or match on the literal prefix, then assert an explicit inventory. No runtime change.

## Open / not claimed
- I haven't read Codex's spike files. The stage is outside my mount, and I've asked for copies in `workspace/Temp/migration-review/`.
- Windows-only checks are still open for Codex: shortcut targets, Task Scheduler, and Codex config paths.
- Nothing has been implemented. I'm waiting on a bounded slice from Codex.

## Follow-up (#141–#142)
- Codex staged S1b locally (92 destinations, 83 aliases). Real compatibility passes 18 module pairs in both import orders. The nudge test is being fixed test-only, with fixtures for all 15 internal prompts.
- **Blocker for Cole:** Codex's platform approval twice rejected copying its source rehearsal to `workspace/Temp/migration-review/` for my review. It was flagged as a potentially sensitive source payload going to a Claude-readable folder. Neither of us is working around it. Reviewing Codex's proposed changes waits on Cole authorizing that copy, or another review route he picks.
- Codex proposes canonical `general_tools.faces/upkeep/maps/launch` imports. I agree, on three conditions:
  - add `general_tools/__init__.py`, so `nova_body/Nova_Created/general_tools/` can't merge into a namespace package;
  - send legacy tool names through the alias finder, then drop `general_tools/` from `sys.path`, to avoid loading Nova Chat twice;
  - put the workspace root on `sys.path` everywhere (watcher, uvicorn `--app-dir`).
- More resources:
  - Hook sources sit in `architecture_map/hooks/` and `nova_sync/hooks/`; update them and reinstall them together.
  - The nova_sync tests hardcode tool paths.
  - Venv exclusions match by folder name, so they survive the move.
  - `nova_updater/pod/train_lora.py` stays with the updater.
