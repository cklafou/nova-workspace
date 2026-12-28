# Last updated: 2026-12-28 23:34:52
# @nova: Publish project files and gallery media, plus eligible private records to their owner-only Drive backup.
"""Drive uploads are additive. Remote-only files survive local renames and deletions."""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[3])

import io
import os
import tempfile
import json
import hashlib
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseUpload
    DRIVE_AVAILABLE = True
except ImportError:
    DRIVE_AVAILABLE = False

# -- Config -------------------------------------------------------------------

WORKSPACE_DIR = _NOVA_WORKSPACE_ROOT
SYNC_DIR      = Path(__file__).parent
ROOT_CONFIG = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Project_Nova" / "drive-root.json"
GALLERY = Path("nova_body/SELF/Avatar/Voice Samples")
FOLDER = "application/vnd.google-apps.folder"
DOC = "application/vnd.google-apps.document"
GALLERY_TYPES = {".wav": "audio/wav", ".html": "text/html", ".md": "text/markdown",
                 ".json": "application/json", ".mp4": "video/mp4"}

# Folders searched for the OAuth client-secret file. Google downloads it with a
# long default name (client_secret_<id>.apps.googleusercontent.com.json), so we
# match by pattern across these dirs rather than requiring an exact filename.
CLIENT_SECRETS_DIRS = [
    Path.home() / "OneDrive" / "Documents",
    Path.home() / "Documents",
    Path.home() / "Downloads",
    Path.home() / "Desktop",
]
CLIENT_SECRETS_PATHS = [d / "client_secrets.json" for d in CLIENT_SECRETS_DIRS]

SCOPES = ["https://www.googleapis.com/auth/drive"]

# Drive's API throws transient 500/503/rate-limit errors under load. The client
# retries these automatically with randomized exponential backoff when execute()
# is given num_retries — so a single blip mid-resync no longer aborts the run.
API_RETRIES = 5

# Never mirror: VCS internals, caches, screenshots, build output, model weights
# (kept local), and the llama runtime binaries.
EXCLUDE_DIRS     = {".git", "__pycache__", "node_modules", ".venv", "venv", "screenshots",
                    "_build", "models", "llama", "temp", "trash", "prompt_cache", "dist", "build", "sessions",
                    ".tmp.driveupload", ".tmp.drivedownload", ".ssh", "secrets", "credentials"}
# Path-prefix excludes (relative to workspace root). logs/ is pure runtime churn
# and would re-trigger a sync every cycle, so it stays out of Gemini's mirror.
EXCLUDE_SUBPATHS = {"Temp/collaboration/", "logs", "nova_body/logs", "nova_body/nova_memory_db", "nova_body/backups", "general_tools/backups",
                    "agents/main/sessions", "nova_body/SELF/Avatar", "general_tools/nova_updater/state"}
INCLUDE_EXTENSIONS = {".py", ".md", ".json", ".jsonl", ".txt", ".cmd", ".ps1", ".html"}
# Files that must never be uploaded -- secrets, sync bookkeeping, or large/churny data.
EXCLUDE_FILES    = {
    ".drive_sync_cache.json", "openclaw.json", "credentials.json", "token.json", "secrets.json",
    "nova_config.json",         # local settings (may hold machine-specific config)
    "nova_drive_token.json",    # OAuth token -- must never leave the local machine
    "client_secrets.json",      # OAuth client secret
    "audit_queue.json",         # large, high-churn runtime queue -- not useful to Gemini
    # ── SECRETS (2026-07-20, Cole) ────────────────────────────────────────────────────
    # "Secrets are fine in folders and files. All files with secrets MUST be excluded
    # from file repository uploads though (git and drive currently)."
    #
    # .gitignore already excluded .env and nova_gateway.json; this list did not. Two
    # exclusion systems that must agree, maintained separately, WILL drift -- and the
    # failure is silent and one-way: you find out a credential left the machine after it
    # has already left. audit_scripts.py::check_secret_exclusions now asserts parity
    # between the two so this can't rot again.
    ".env",                     # any environment/secret file
    "nova_gateway.json",        # holds the Discord token
    ".auth_token",              # tunnel bearer token (see Orient/OPERATIONS.md#security-model)
    "nova_users.json",          # device identities + their token hashes
}

# Any file whose NAME ends with one of these is treated as a secret and never uploaded,
# regardless of where it lives. Belt to EXCLUDE_FILES' braces: a new credential file with
# an obvious name is protected the day it is created, not the day someone remembers.
SECRET_SUFFIXES  = (".pem", ".key", ".p12", ".pfx", ".keystore",
                    "_token.json", "_secret.json", "_secrets.json", ".credentials.json")
# Directory-name PREFIXES to skip (dynamic names that an exact match can't catch).
# The Nova app runs a Chrome --app window with a per-pid profile dir
# (.nova_app_profile_<pid>) created inside the workspace. Its files are locked
# SQLite/JSON; trying to read one to upload it HANGS the sync and locked the server
# (Cole, 2026-05-26). They're also worthless to Gemini. Skip any path part starting
# with one of these prefixes.
EXCLUDE_DIR_PREFIXES = (".nova_app_profile",)

# Personal records that Git ignores on purpose (upkeep/privacy_guard.py decides which). They have
# no other off-site copy, so the project pass also keeps exact copies under this Drive folder.
PRIVATE_FOLDER = "Private_Backup"
PRIVATE_ROOTS = ("logs", "workspace/nova_body/memory", "workspace/nova_body/Tasking",
                 "workspace/nova_body/Nova_Created/Cole_journal", "workspace/nova_body/nova_witness")
PRIVATE_IMAGES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


# -- Auth ---------------------------------------------------------------------

def _get_client_secrets():
    # 1) exact name in the known dirs (back-compat)
    for p in CLIENT_SECRETS_PATHS:
        if p.exists():
            return p
    # 2) Google's default download name, anywhere in the known dirs (newest wins)
    matches = []
    for d in CLIENT_SECRETS_DIRS:
        if d.is_dir():
            matches += list(d.glob("client_secret*.json"))
    if matches:
        return max(matches, key=lambda p: p.stat().st_mtime)
    return None


def _save_authorization(path, creds):
    # Replace only after Google has issued renewable credentials. Keep a failed login
    # from destroying a previously usable connection or leaving a partial JSON file.
    if not creds.refresh_token:
        raise RuntimeError("Google did not issue a refresh token. Run --reauthorize again.")
    fd, pending = tempfile.mkstemp(dir=path.parent, prefix=".nova-auth-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
        os.replace(pending, path)
    finally:
        Path(pending).unlink(missing_ok=True)


def _connect(*, reauthorize=False):
    if not DRIVE_AVAILABLE:
        raise RuntimeError("Install google-auth-oauthlib, google-auth-httplib2 and google-api-python-client.")
    secrets_path = _get_client_secrets()
    if not secrets_path:
        raise RuntimeError("Google desktop client configuration missing in Documents/Downloads/Desktop.")
    token_path = secrets_path.parent / "nova_drive_token.json"
    if reauthorize:
        print("[drive] Complete Google sign-in and consent in the browser within ten minutes.", flush=True)
        flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent", access_type="offline",
                                      timeout_seconds=600, authorization_prompt_message=None)
        _save_authorization(token_path, creds)
    else:
        if not token_path.exists():
            raise RuntimeError("Google login required. Run drive.py --reauthorize.")
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        if not creds.valid:
            try:
                creds.refresh(Request())
            except Exception as exc:
                if "invalid_grant" in str(exc):
                    raise RuntimeError("Google authorization expired. Run drive.py --reauthorize.") from None
                raise
            _save_authorization(token_path, creds)
    return build("drive", "v3", credentials=creds, cache_discovery=False)


# -- Local file scanning ------------------------------------------------------

def _file_checksum(path):
    try:
        return hashlib.md5(path.read_bytes()).hexdigest()
    except Exception:
        return None


def _scan_local_files(allowed=None):
    """Prune before opening files, including ignored local state and junctions."""
    import os
    from pathlib import Path
    files = {}
    excluded = {part.casefold() for part in EXCLUDE_DIRS}
    prefixes = tuple(sub.rstrip("/").casefold() + "/" for sub in EXCLUDE_SUBPATHS)
    for folder, dirs, names in os.walk(WORKSPACE_DIR):
        root = Path(folder)
        dirs[:] = [d for d in dirs if d.casefold() not in excluded
                   and not d.casefold().startswith(EXCLUDE_DIR_PREFIXES)
                   and not ((root / d).relative_to(WORKSPACE_DIR).as_posix().casefold() + "/").startswith(prefixes)
                   and (root / d).resolve() == root / d]
        for name in names:
            path = root / name
            rel = path.relative_to(WORKSPACE_DIR).as_posix()
            if allowed is not None and rel not in allowed:
                continue
            lower = name.casefold()
            if (path.suffix.lower() not in INCLUDE_EXTENSIONS or lower in EXCLUDE_FILES
                    or lower.startswith(("client_secret", ".env", ".nova-"))
            or (lower.startswith(".") and lower != ".drive_sync_cache.json")
            or lower in {"id_rsa", "id_ed25519", "api_key", "passwords.txt", "password.txt", "api_key.txt", "token.txt"}
                    or lower.endswith(SECRET_SUFFIXES) or lower == "gemini_index.md"
                    or path.is_symlink() or not path.is_file()):
                continue
            # Only the legacy standalone inventory needs checksums. The publisher
            # hashes the exact bytes it sends, so avoid reading every project file twice.
            if allowed is not None:
                files[rel] = None
            else:
                checksum = _file_checksum(path)
                if checksum:
                    files[rel] = checksum
    return files


def _is_credential(name):
    lower = name.casefold()
    return (lower in EXCLUDE_FILES - {"audit_queue.json", ".drive_sync_cache.json"}
            or lower.startswith(("client_secret", ".env", ".nova-"))
            or (lower.startswith(".") and lower != ".drive_sync_cache.json")
            or lower in {"id_rsa", "id_ed25519", "api_key", "passwords.txt", "password.txt", "api_key.txt", "token.txt"}
            or lower.endswith(SECRET_SUFFIXES + (".secret.json", "_credentials.json")))


def _private_paths():
    """Yield (path, repository-relative path) for protected records. Never credentials or databases."""
    sys.path.insert(0, str(_NOVA_WORKSPACE_ROOT))
    try:
        from general_tools.upkeep.privacy_guard import protected_path
    finally:
        sys.path.pop(0)
    repo = WORKSPACE_DIR.parent
    for root in PRIVATE_ROOTS:
        base = repo / root
        if base.resolve() != base:
            continue
        for folder, dirs, names in os.walk(base):
            here = Path(folder)
            # Not EXCLUDE_DIRS: it skips every folder named "llama", and logs/llama holds conversations.
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d.casefold() not in {"__pycache__", "secrets", "credentials", "venv", "node_modules"}
                             and (here / d).resolve() == here / d)
            for name in sorted(names):
                path = here / name
                relative = path.relative_to(repo)
                if (protected_path(relative.as_posix()) and not _is_credential(name)
                        and (path.suffix.lower() in INCLUDE_EXTENSIONS | set(PRIVATE_IMAGES)
                             or relative.as_posix() == "workspace/nova_body/Tasking/tasks")
                        and path.resolve() == path and path.is_file() and path.stat().st_nlink == 1):
                    yield path, relative


def _require_private(item):
    """Drive omits shared on some items. Never interpret a missing field as private."""
    if (item.get("ownedByMe") is not True or item.get("shared") is not False
            or item.get("trashed") is not False or item.get("driveId")):
        raise RuntimeError("Private backup blocked. Check ownership, sharing and trash on Drive.")


def _backup_private(remote):
    """Refresh protected records under the pinned Drive root. Preserve older restricted plans."""
    plan = ROOT_CONFIG.with_name("private-backup.json")
    if not plan.is_file():
        raise RuntimeError("Private backup is not configured.")
    config = json.loads(plan.read_text(encoding="utf-8"))
    if not remote.root_id or remote.root_id != config.get("project_folder_id"):
        raise RuntimeError("Private backup destination changed. Check the local plan.")
    mode = config.get("scope", "paths")
    approved = config.get("paths")
    if mode == "paths":
        if (not isinstance(approved, list) or not approved
                or not all(isinstance(k, str) and k for k in approved) or len(set(approved)) != len(approved)):
            raise RuntimeError("Invalid private backup path list.")
    elif mode != "protected_records":
        raise RuntimeError("Unknown private backup scope.")
    remote.begin_private()
    # Only paths found by the filtered local scan can be read, even in restricted mode.
    local = {rel.as_posix(): path for path, rel in _private_paths()}
    if mode == "paths":
        additions = len(local.keys() - set(approved))
        if additions:
            print(f"[drive] Private backup: {additions} new local records need review. Not uploaded.", flush=True)
        missing = len(set(approved) - local.keys())
        if missing:
            print(f"[drive] Private backup: {missing} local records absent. Remote copies retained.", flush=True)
        local = {key: local[key] for key in approved if key in local}
    uploaded = unchanged = failed = 0
    for key, path in sorted(local.items()):
        try:
            if path.resolve() != path or path.stat().st_nlink != 1:
                raise RuntimeError("File changed during selection.")
            mime = PRIVATE_IMAGES.get(path.suffix.lower(), "text/plain")
            data = path.read_bytes()
        except FileNotFoundError:
            # Short-lived inbox and task files can disappear between listing and reading.
            print("[drive] Local record disappeared. Remote copy retained.", flush=True)
            continue
        except OSError as exc:
            failed += 1
            print(f"[drive] Private record read failed: {_error(exc)}", flush=True)
            continue
        try:
            if remote.publish(Path(PRIVATE_FOLDER) / key, data, mime):
                uploaded += 1
            else:
                unchanged += 1
        except RuntimeError:
            # A failed ownership/sharing check must halt the pass. Omit personal paths from logs.
            raise RuntimeError("Private backup stopped. Check Drive privacy, duplicates and checksums.") from None
        except Exception as exc:
            failed += 1
            print(f"[drive] Private backup failed for one record: {_error(exc)}", flush=True)
    print(f"[drive] Private backup: {uploaded} uploaded, {unchanged} matching, {failed} failed.", flush=True)
    return uploaded, unchanged, failed


def _gallery_paths():
    """Only review assets, including files intentionally ignored by Git."""
    base = WORKSPACE_DIR / GALLERY
    if not base.is_dir() or base.resolve() != base:
        return
    for name in ("Listen.html", "README.md", "collection.json", "callbacks.json", "auditions50.json",
                 "Play all 50.mp4", "Contenders.mp4", "Auditions 50.mp4"):
        path = base / name
        if path.is_file() and path.resolve() == path:
            yield path
    for name in ("New", "Earlier"):
        directory = base / name
        if directory.is_dir() and directory.resolve() == directory:
            for folder, dirs, names in os.walk(directory):
                here = Path(folder)
                dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d.casefold() not in EXCLUDE_DIRS
                                 and (here / d).resolve() == here / d)
                for filename in sorted(names):
                    path = here / filename
                    if (path.suffix.casefold() == ".wav" and not filename.startswith(".")
                            and path.is_file() and path.resolve() == path):
                        yield path


def _save_root(folder_id):
    ROOT_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    pending = ROOT_CONFIG.with_suffix(".tmp")
    pending.write_text(json.dumps({"project_folder_id": folder_id}) + "\n", encoding="utf-8")
    os.replace(pending, ROOT_CONFIG)


def _root_id(explicit):
    if explicit:
        return explicit
    if ROOT_CONFIG.exists():
        return json.loads(ROOT_CONFIG.read_text(encoding="utf-8"))["project_folder_id"]
    raise RuntimeError("Select the private Project_Nova folder with --drive-root FOLDER_ID.")


class DriveFolder:
    """One fresh remote listing per visited folder per pass, including all result pages."""

    def __init__(self, service, root_id):
        self.api = service.files()
        self.root_id = root_id
        root = self.api.get(fileId=root_id, fields="name,mimeType,trashed,capabilities(canAddChildren)").execute(
            num_retries=API_RETRIES)
        if root.get("trashed") or root.get("mimeType") != FOLDER or not root.get("capabilities", {}).get("canAddChildren"):
            raise RuntimeError("Selected Drive root is missing, trashed or not writable.")
        self.listings = {}
        self.private = False

    def begin_private(self):
        """Recheck the root now and fetch fresh private listings even after a long project pass."""
        root = self.api.get(fileId=self.root_id, fields="shared,ownedByMe,trashed,driveId").execute(
            num_retries=API_RETRIES)
        _require_private(root)
        self.listings.clear()
        self.private = True

    def _fields(self, fields):
        return fields + ",shared,ownedByMe,trashed,driveId" if self.private else fields

    def lookup(self, parent, name):
        if parent not in self.listings:
            children = {}
            token = None
            while True:
                page = self.api.list(
                    q=f"'{parent}' in parents and trashed=false", pageSize=1000, pageToken=token,
                    fields="nextPageToken,files(" + self._fields("id,name,mimeType,md5Checksum,appProperties") + ")"
                ).execute(num_retries=API_RETRIES)
                for item in page.get("files", []):
                    children.setdefault(item["name"], []).append(item)
                token = page.get("nextPageToken")
                if not token:
                    break
            self.listings[parent] = children
        found = self.listings[parent].get(name, [])
        if len(found) > 1:
            raise RuntimeError(f"Multiple Drive entries named {name!r}. Resolve the duplicate before retrying.")
        if found and self.private:
            _require_private(found[0])
        return found[0] if found else None

    def folder(self, parent, name):
        item = self.lookup(parent, name)
        if item is None:
            # A timed-out create may already have succeeded. Re-list next pass before retrying.
            item = self.api.create(body={"name": name, "parents": [parent], "mimeType": FOLDER},
                                   fields=self._fields("id,name,mimeType")).execute(num_retries=0)
            if self.private:
                _require_private(item)
            self.listings[parent][name] = [item]
        if item["mimeType"] != FOLDER:
            raise RuntimeError(f"Expected a Drive directory at {name!r}.")
        return item["id"]

    def publish(self, relative, data, mime=None):
        """Preserve raw review assets and existing file IDs. Match binary content by remote MD5."""
        parent = self.root_id
        for part in relative.parts[:-1]:
            parent = self.folder(parent, part)
        name = relative.name
        old = self.lookup(parent, name)
        # Large generated maps exceed the practical Google Docs character limit.
        # Keep those as downloadable source files when first publishing them.
        new_kind = "text/plain" if len(data) > 1_000_000 else DOC
        kind = old["mimeType"] if old else (mime or new_kind)
        digest = hashlib.md5(data).hexdigest()
        if kind == DOC and mime is None:
            if old and old.get("appProperties", {}).get("novaSourceMd5") == digest:
                return False
            body = {"mimeType": DOC, "appProperties": {"novaSourceMd5": digest}}
            content_type = "text/plain"
        elif kind.startswith("application/vnd.google-apps."):
            raise RuntimeError(f"Existing Drive type conflicts with {relative}.")
        else:
            content_type = mime or kind
            if old and old.get("md5Checksum") == digest and (mime is None or kind == mime):
                return False
            body = {"mimeType": content_type}
        media = MediaIoBaseUpload(io.BytesIO(data), mimetype=content_type, resumable=False)
        fields = self._fields("id,name,mimeType,md5Checksum,appProperties")
        if old:
            item = self.api.update(fileId=old["id"], body=body, media_body=media,
                                   fields=fields).execute(num_retries=API_RETRIES)
        else:
            body.update(name=name, parents=[parent])
            item = self.api.create(body=body, media_body=media, fields=fields).execute(num_retries=0)
        if self.private:
            _require_private(item)
        self.listings[parent][name] = [item]
        if item.get("mimeType") != body["mimeType"]:
            raise RuntimeError(f"Drive returned the wrong media type for {relative}.")
        if kind != DOC and item.get("md5Checksum") != digest:
            raise RuntimeError(f"Drive checksum mismatch for {relative}.")
        return True


# -- Gemini Index -------------------------------------------------------------

# Descriptions keyed by filename -- current architecture (nova_body/general_tools/SELF).
# Anything not listed falls back to a generic "<EXT> file" description.
FILE_DESCRIPTIONS = {
    # Root workspace files
    "AGENTS.md":       "Operating rules and agent behavior definitions",
    "NOVA.md":         "Nova's identity, soul, personality, and values",
    "TOOLS.md":        "Tool reference and exec patterns",
    "README.md":       "Project overview",
    # memory/
    "STATUS.md":       "Current project state and mission -- READ FIRST",
    "JOURNAL.md":      "Nova's running session log -- READ SECOND",
    "COLE.md":         "Who Cole is and Nova's notes about him",
    "Design_Principles.md": "Living best-practices Nova learns from (suggestions, not hard rules)",
    "cole_intent.json": "Latest standing directive from Cole (chat -> autonomy)",
    "autonomy_state.json": "Nova's persisted wake/sleep + focus + reflection state",
    "touch_state.json": "Touch sense snapshot -- what is interacting with Nova right now",
    # SELF/ (self-model)
    "00_START_HERE.md": "Auto-generated entry point into Nova's self-model",
    "01_identity.md":  "Who Nova is -- core identity",
    "02_how_i_work.md": "Operating rules, Priority 0, yield protocol, autonomy flow",
    "03_body_manifest.md": "Nova's body architecture (senses, cortex, motor)",
    "manifest.json":   "Generated body manifest -- parts, refs, drift flags",
    # general_tools/nova_sync
    "watcher.py":      "GitHub push + Drive sync + backup. Modes: --push, --pup, --full",
    "drive.py":        "Project, gallery and approved private backup uploads to Drive",
    "backup.py":       "Session snapshots on boot, weekly full backups",
    "dir_patch.py":    "Import-path auditor -- scans .py/.md for stale references",
    "build_manifest.py": "Regenerates SELF/ body manifest from the live tree",
    # general_tools/nova_chat (the chat server + clients)
    "server.py":       "Nova Chat FastAPI/WebSocket server + autonomy daemon",
    "tool_router.py":  "Safe tool dispatch for Nova (read/write/list/run + task board)",
    "transcript.py":   "Chat transcript -> model messages builder",
    "workspace_context.py": "Builds Nova's on-demand context block",
    # nova_body/nova_cortex
    "executive.py":    "Two-phase wake: reflect -> decide -> execute; board actions",
    "tasking.py":      "Id-keyed task board (status + progress log)",
    # nova_body/nova_senses
    "clock.py":        "Time-sense: stamps, since-human, scheduling helpers",
    "environment.py":  "Senses Cole's directive/typing + workspace change fingerprint",
    "touch.py":        "Touch sense -- what is interacting with Nova (viewers, agents)",
}


def _gemini_index_paths():
    """Walk the active-file index for standalone previews. Live publishing supplies filtered paths."""
    import os

    for folder, directories, filenames in os.walk(WORKSPACE_DIR):
        root = Path(folder)
        kept = []
        for name in directories:
            rel = (root / name).relative_to(WORKSPACE_DIR)
            parts = tuple(part.casefold() for part in rel.parts)
            if name in EXCLUDE_DIRS or name.startswith(EXCLUDE_DIR_PREFIXES):
                continue
            if "temp" in parts or parts[:2] == ("_admin", "trash"):
                continue
            if any(rel.as_posix().startswith(sub.rstrip("/")) for sub in EXCLUDE_SUBPATHS):
                continue
            kept.append(name)
        directories[:] = sorted(kept)
        for name in sorted(filenames):
            yield root / name


def _build_gemini_index_content(paths=None) -> str:
    """
    Build the GEMINI_INDEX.md content as a manifest table.
    Uses full relative paths (workspace/...) as deterministic search keys.
    Returns text only; the caller handles local persistence and any cloud upload.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = ["<!-- @nova: Generated search-key index of active workspace files, excluding archived trash and temporary work. -->"]
    lines.append("# GEMINI_INDEX.md -- Nova Workspace Session Manifest")
    lines.append(f"_Last updated: {timestamp}_")
    lines.append("")
    lines.append("## INITIALIZATION PROTOCOL")
    lines.append("Run these steps at the start of every session in order:")
    lines.append("")
    lines.append("```")
    lines.append("Step 1: @Google Drive: Open the configured Project_Nova folder")
    lines.append("Step 2: @Google Drive: Open GEMINI_INDEX.md at the project root")
    lines.append("Step 3: Use the Search Key column below for all subsequent file lookups.")
    lines.append("```")
    lines.append("")
    lines.append("**Rule: Never guess a path. Only search using the exact string in the Search Key column.**")
    lines.append("")
    lines.append("## START HERE EVERY SESSION")
    lines.append("")
    lines.append("| File | Search Key | Description |")
    lines.append("|------|-----------|-------------|")
    lines.append("| STATUS.md | `workspace/nova_body/memory/STATUS.md` | Current project state -- READ FIRST |")
    lines.append("| JOURNAL.md | `workspace/nova_body/memory/JOURNAL.md` | Nova's session log -- READ SECOND |")
    lines.append("| COLE.md | `workspace/nova_body/memory/COLE.md` | Who Cole is and Nova's notes |")
    lines.append("| NOVA.md | `workspace/NOVA.md` | Nova's identity and values |")
    lines.append("| 00_START_HERE.md | `workspace/nova_body/SELF/core/00_START_HERE.md` | Entry into Nova's self-model |")
    lines.append("")

    # Build full manifest table by scanning workspace
    sections = {}

    for path in sorted(_gemini_index_paths() if paths is None else paths):
        if not path.is_file():
            continue
        try:
            rel = path.relative_to(WORKSPACE_DIR)
            rel_str = str(rel).replace("\\", "/")
            parts = rel.parts
        except ValueError:
            continue

        if any(excl in parts for excl in EXCLUDE_DIRS):
            continue
        if any(part.startswith(EXCLUDE_DIR_PREFIXES) for part in parts):
            continue
        if any(rel_str.startswith(sub) for sub in EXCLUDE_SUBPATHS):
            continue
        if path.suffix.lower() not in INCLUDE_EXTENSIONS:
            continue
        if path.name in EXCLUDE_FILES or path.name == "GEMINI_INDEX.md":
            continue

        search_key = f"workspace/{rel_str}"
        desc = FILE_DESCRIPTIONS.get(path.name, f"{path.suffix.upper()[1:]} file")

        section = parts[0] if len(parts) > 1 else "root"
        if section not in sections:
            sections[section] = []
        sections[section].append((path.name, search_key, desc))

    # Root files first
    if "root" in sections:
        lines.append("## Root Files")
        lines.append("")
        lines.append("| Filename | Search Key | Description |")
        lines.append("|----------|-----------|-------------|")
        for fname, key, desc in sections["root"]:
            lines.append(f"| {fname} | `{key}` | {desc} |")
        lines.append("")

    # Other sections, in a friendly order
    section_order = ["memory", "SELF", "nova_body", "general_tools", "Tasking", "skills"]
    other_sections = [s for s in sorted(sections) if s not in ("root",) + tuple(section_order)]

    for section in section_order + other_sections:
        if section not in sections or section == "root":
            continue
        lines.append(f"## {section}/")
        lines.append("")
        lines.append("| Filename | Search Key | Description |")
        lines.append("|----------|-----------|-------------|")
        for fname, key, desc in sections[section]:
            lines.append(f"| {fname} | `{key}` | {desc} |")
        lines.append("")

    lines.append("---")
    lines.append("_This manifest is auto-generated on every Drive sync by nova_sync/drive.py._")
    lines.append("_Do not edit manually -- changes will be overwritten._")

    return "\n".join(lines)


def _project_paths():
    # Also honor the project's existing ignore rules for local-only files. No staging or commits.
    def listed(flag):
        raw = subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", flag, "--exclude-standard", "--", "."],
            cwd=WORKSPACE_DIR)
        return {p.decode("utf-8") for p in raw.split(b"\0") if p}

    # A tracked file can subsequently become ignored. Its local contents stay private too.
    allowed = listed("--others") - listed("--ignored")
    return sorted(WORKSPACE_DIR / rel for rel in _scan_local_files(allowed))


def _index_bytes(paths):
    text = _build_gemini_index_content(paths)
    local = SYNC_DIR / "GEMINI_INDEX.md"
    if local.exists():
        previous = local.read_text(encoding="utf-8")
        if previous.splitlines()[3:] == text.splitlines()[3:] and previous.splitlines()[:2] == text.splitlines()[:2]:
            return previous.encode("utf-8")
    pending = local.with_suffix(".md.tmp")
    pending.write_text(text, encoding="utf-8")
    os.replace(pending, local)
    return text.encode("utf-8")


def _error(exc):
    # Keep OAuth callback data and HTTP response bodies out of watcher logs.
    if isinstance(exc, RuntimeError):
        return str(exc)
    status = getattr(getattr(exc, "resp", None), "status", None)
    return type(exc).__name__ + (f" (HTTP {status})" if status else "")


@contextmanager
def _publisher_lock():
    """Serialize launcher's worker and standalone passes. The OS releases the lock on exit."""
    ROOT_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    with ROOT_CONFIG.with_suffix(".lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError("Another Drive pass is running. Retry after it completes.") from None
        yield


def sync_to_drive(*, gallery_only=False, private_only=False, root_id=None):
    try:
        with _publisher_lock():
            if private_only:
                return _backup_private(DriveFolder(_connect(), _root_id(root_id)))[2] == 0
            return _publish_pass(gallery_only=gallery_only, root_id=root_id)
    except Exception as exc:
        print(f"[drive] Could not start pass: {_error(exc)}", flush=True)
        return False


def _publish_pass(*, gallery_only=False, root_id=None):
    """Publish one pass without deleting remote content. Failures retry on the next pass."""
    uploaded = unchanged = failed = 0
    try:
        target = _root_id(root_id)
        remote = DriveFolder(_connect(), target)
        if root_id:
            _save_root(target)
        gallery = list(_gallery_paths())
        if gallery_only and not gallery:
            raise RuntimeError(f"No review files yet under {GALLERY}. Waiting for the collection.")
        project = []
        if not gallery_only:
            try:
                project = _project_paths()
            except Exception as exc:
                failed += 1
                print(f"[drive] Project listing unavailable: {_error(exc)}", flush=True)
        for path in gallery + project:
            relative = Path("workspace") / path.relative_to(WORKSPACE_DIR)
            try:
                mime = GALLERY_TYPES[path.suffix.lower()] if path.is_relative_to(WORKSPACE_DIR / GALLERY) else None
                if remote.publish(relative, path.read_bytes(), mime):
                    uploaded += 1
                    print(f"[drive] Uploaded {relative}", flush=True)
                else:
                    unchanged += 1
            except Exception as exc:
                failed += 1
                print(f"[drive] Failed {relative}: {_error(exc)}", flush=True)
        if not gallery_only and project and not failed:
            remote.publish(Path("GEMINI_INDEX.md"), _index_bytes(project))
        if not gallery_only and ROOT_CONFIG.with_name("private-backup.json").exists():
            try:
                failed += _backup_private(remote)[2]
            except Exception as exc:
                failed += 1
                print(f"[drive] Private backup skipped: {_error(exc)}", flush=True)
        print(f"[drive] {uploaded} uploaded, {unchanged} matching, {failed} failed.", flush=True)
        return failed == 0
    except Exception as exc:
        print(f"[drive] Sync incomplete: {_error(exc)}", flush=True)
        return False


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Manage the existing Google Drive workspace mirror.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--full", action="store_true", help="Reconcile all eligible files without deleting remote content (also the default).")
    modes.add_argument("--reauthorize", action="store_true", help="Renew Google login in the browser without syncing.")
    modes.add_argument("--private-backup", action="store_true",
                       help=f"Only copy eligible Git-ignored personal records to the unshared {PRIVATE_FOLDER} folder.")
    parser.add_argument("--drive-root", help="Writable project folder ID. Remembered locally after validation.")
    args = parser.parse_args()
    if args.reauthorize:
        try:
            _connect(reauthorize=True)
        except Exception as exc:
            # Authorization exceptions can contain private callback parameters.
            print(f"[drive] Google login did not finish ({type(exc).__name__}). Check the browser and desktop client configuration.")
            raise SystemExit(1)
        print("[drive] Google authorization saved. No mirror files changed.")
        raise SystemExit(0)
    success = sync_to_drive(private_only=args.private_backup, root_id=args.drive_root)
    print("Success!" if success else "Failed -- check errors above.")
    raise SystemExit(0 if success else 1)
