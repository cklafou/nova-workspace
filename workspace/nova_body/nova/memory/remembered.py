# Last updated: 2026-12-28 20:34:24
# @nova: Keep what Cole and his trusted team tell Nova to keep, checked against their real words and shown to her in every chat.
"""A short list that survives a new conversation.

On 2026-12-27 Cole corrected what she said about the project's goal. She answered "I'll keep that version
straight now" and saved nothing. Every entry here needs the person's exact words, found in the real chat
record, so she cannot keep something nobody said. Cole can read, edit or delete anything in the file.
"""
import os
import re
import uuid
from datetime import datetime

from nova_paths import body_path

FILE = "REMEMBERED.md"
MAX_NOTE, MAX_QUOTE, MAX_TOTAL = 300, 700, 6000
HEADER = ("# What I was told to keep\n"
          "_Said to me by Cole or his trusted team, in their exact words. I add to it with the `remember` tool. "
          "Cole can edit or delete anything here._\n")
QUESTION = (
    "[System] Your reply was delivered. Look only at the message you just answered and at that reply. Did they tell "
    "you or correct something that should still be true in your next conversation: a goal, a decision, a preference, "
    "a fact about them or the project, or how you should behave? Then make one remember call, with their exact words "
    "as the quote. Or did they ask you to keep a question open, or did you say you would, and it is not on your board? "
    "Then make one defer_task call with a title, so that what you said is true. If it was small talk, a job for right "
    "now, or already kept, reply with exactly NONE. They will not see this answer.")
_ENTRY = re.compile(r"(?m)^- \*\*r(\d+)\*\*.*(?:\n(?!- \*\*r\d+\*\*).*)*")
_SECRET = re.compile(r"\b(?:password|passcode|pin|api[ _-]?key|token|secret)\b\s*(?:is|=|:)\s*\S+", re.I)


def _path():
    return body_path("memory") / FILE


def _plain(text):
    text = str(text or "").translate(str.maketrans("\u2018\u2019\u201c\u201d", "''\"\""))
    return " ".join(text.split()).casefold()


def _read():
    try:
        return _path().read_text(encoding="utf-8")
    except FileNotFoundError:
        return HEADER


def _who_said(quote):
    """The trusted person whose recent message contains these words, or None."""
    from nova.checking import witness
    from nova.thinking import principals
    wanted = _plain(quote)
    for row in reversed(witness._rows(400)):
        author = str(row.get("author") or "")
        if (author not in ("", "Nova", "System") and principals.role_of(author) != principals.UNTRUSTED
                and wanted in _plain(row.get("content"))):
            return author
    return None


def remember(note="", quote="", replaces=""):
    """Add, replace or (with no note) drop one entry. Returns (saved, message)."""
    note, quote = " ".join(str(note or "").split()), " ".join(str(quote or "").split()).strip("\"\u201c\u201d")
    target = re.sub(r"\D", "", str(replaces or ""))
    if len(quote) < 8:
        return False, "Nothing saved. Give their exact words as quote."
    if len(quote) > MAX_QUOTE or len(note) > MAX_NOTE:
        return False, f"Nothing saved. Quote only the key sentence (up to {MAX_QUOTE} characters) and keep note under {MAX_NOTE}."
    if not note and not target:
        return False, "Nothing saved. Say in note what it means for you."
    if _SECRET.search(note + " " + quote):
        return False, "Nothing saved. Passwords, keys and codes do not belong here."
    who = _who_said(quote)
    if who is None:
        return False, "Nothing saved. Those words are not in the recent chat record. Copy them exactly from the message."
    text = _read()
    entries = {m[1]: m[0] for m in _ENTRY.finditer(text)}
    if target and target not in entries:
        return False, f"Nothing saved. There is no r{target}."
    same = next((k for k, body in entries.items() if k != target and _plain(quote) in _plain(body)), None)
    if note and same:
        return False, f"Already kept as r{same}."
    if target:
        text = text.replace(entries[target], "").rstrip() + "\n"
    if note:
        number = target or str(max(map(int, entries), default=0) + 1)
        text = text.rstrip() + f"\n\n- **r{number}** · {datetime.now():%Y-%m-%d} · {who}: \"{quote}\"\n  {note}\n"
        if len(text) > MAX_TOTAL:
            return False, "Nothing saved. The list is full. Merge two entries with replaces first."
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{FILE}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return True, (f"Kept as r{number}. You will see it in every conversation." if note else f"Dropped r{target}.")


def for_prompt():
    """The entries for her live context, or an empty string."""
    try:
        text = _read()
    except OSError:
        return "[What I was told to keep could not be read. Do not guess at it.]"
    body = text.split("_\n", 1)[-1].strip() if text.startswith("# ") else text.strip()
    if not body:
        return ""
    return ("--- WHAT I WAS TOLD TO KEEP (their exact words; newer than my other notes) ---\n" + body[:MAX_TOTAL])
