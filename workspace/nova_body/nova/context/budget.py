# @nova: Fit text context without losing the current request or persisted task checkpoint to tool-output clipping.
# Last updated: 2026-10-06 03:19:20
"""Pure text-budget estimation; image tokens and exact tokenizer costs remain provider-dependent."""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))
from copy import deepcopy
from nova.runtime.conversation import ANCHOR; from nova.runtime.conversation import BODY_RECORD; from nova.runtime.conversation import RECEIPT_ANCHOR
import re

CONTINUITY_START = "--- TASK CONTINUITY ---"
CONTINUITY_END = "--- END TASK CONTINUITY ---"
LIVE_FLOOR = 12000  # live context gives way before identity text, but keeps its clock and tasks
LIVE_END = "[End System Live Context]"
# Old history leaves in steps this large. This runs before every provider call: dropping just enough
# each time moved the cut on every tool step, and llama.cpp then re-read the whole prompt (~40 s).
TRIM_STEP = 12000
OMITTED = "\n[context shortened; use task records or smaller file reads for omitted details]\n"


def content_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(part.get("text", "") for part in content
                       if isinstance(part, dict) and isinstance(part.get("text"), str))
    return ""


def text_size(messages):
    return sum(len(content_text(message.get("content"))) for message in messages)


def prompt_char_budget(ctx_limit=65536, max_output=16384, prompt_max=174000):
    # Keep the established 3.4 chars/token estimate, with 4096 tokens for template,
    # estimation error and other overhead. This is not exact tokenizer accounting.
    tokens = int(ctx_limit) - int(max_output) - 4096
    if tokens <= 0:
        raise ValueError("Context window must exceed output reserve plus 4096 tokens")
    return min(int(prompt_max), int(tokens * 3.4))


def _clip_text(text, limit, preserve_checkpoint=False):
    limit = max(0, int(limit))
    if len(text) <= limit:
        return text
    marker = OMITTED[:limit]
    available = limit - len(marker)
    if preserve_checkpoint:
        start = text.find(CONTINUITY_START)
        end = text.find(CONTINUITY_END, start + len(CONTINUITY_START)) if start >= 0 else -1
        if end >= 0:
            end += len(CONTINUITY_END)
            checkpoint = text[start:end]
            if len(checkpoint) <= available:
                # Retain the normal instruction prefix plus the whole checkpoint even
                # when identity/memory files have pushed that checkpoint to the tail.
                other = text[:start] + text[end:]
                return other[:available - len(checkpoint)] + marker + checkpoint
    return text[:available] + marker


def _is_live(message):
    return message.get(BODY_RECORD) == "live"


def _clip_message(message, limit):
    message = deepcopy(message)
    content = message.get("content", "")
    if _is_live(message):
        # Keep both ends of the fence or send nothing: a half-open fence would blur into its neighbours.
        opening, _, body = content.partition("\n")
        room = int(limit) - len(opening) - len(LIVE_END) - 2
        body = _clip_text(body.removesuffix("\n" + LIVE_END), room, True)
        message["content"] = f"{opening}\n{body}\n{LIVE_END}" if room > len(OMITTED) else ""
    elif isinstance(content, str):
        message["content"] = _clip_text(content, limit, message.get("role") == "system")
    elif isinstance(content, list):
        # Keep image parts unchanged; cap the combined textual parts, not each part.
        remaining = max(0, int(limit))
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                part["text"] = _clip_text(part["text"], remaining)
                remaining -= len(part["text"])
    return message


def _current_request(messages):
    users = [i for i, m in enumerate(messages) if m.get("role") == "user"]
    # Nova Chat labels human/peer turns. Tool results are also role=user, so the
    # newest role=user alone may be a receipt rather than the request being served.
    labelled = [i for i in users if re.match(r"^[^\n]{1,100} → you:", content_text(messages[i].get("content")))]
    if labelled:
        return labelled[-1]
    # Headless ticks have one unlabelled original request. Internal repair/audit
    # prompts also use role=user; they must not replace that request's identity.
    internal = ("[System ", "[System:", "[System]", "Screenshot from ",
                "[Your witness", "[reach_watcher", "[The cloud arbiter",
                "[The witness raised a concern")
    actual = [i for i in users if not content_text(messages[i].get("content")).startswith(internal)]
    return (actual or users or [None])[-1]


def anchor_current_request(messages):
    """Mark the original request once, before continuation messages are appended."""
    index = _current_request(messages)
    if index is not None:
        messages[index][ANCHOR] = True
    return messages


def fit_messages(messages, *, max_chars=174000, per_message=24000):
    """Bound all text, preserving system context, current request and newest turn.

    Ordinary messages are capped individually; systems are only shortened if the
    total budget requires it. Older history goes first. No minimum-turn override
    may silently exceed the budget. Extremely small budgets can still shorten
    critical content and visibly mark the omission. Explicit active-turn anchors
    are never shortened; if those alone overflow, fail explicitly instead.
    """
    budget = max(0, int(max_chars))
    cap = max(0, int(per_message))
    fitted = [deepcopy(m) if m.get("role") == "system" or m.get(ANCHOR) or m.get(RECEIPT_ANCHOR) or _is_live(m)
              else _clip_message(m, cap)
              for m in messages]
    current = _current_request(fitted)
    newest = next((i for i in range(len(fitted) - 1, -1, -1)
                   if fitted[i].get("role") != "system" and not _is_live(fitted[i])), None)
    anchors = {i for i, m in enumerate(fitted) if m.get(ANCHOR) or m.get(RECEIPT_ANCHOR)}
    if sum(len(content_text(fitted[i].get("content"))) for i in anchors) > budget:
        raise ValueError("Accepted conversation requests and completed-action records exceed the context budget; none were silently discarded")
    live = [i for i, m in enumerate(fitted) if _is_live(m)]
    protected = {i for i in (current, newest) if i is not None} | anchors | set(live)
    kept = list(range(len(fitted)))
    total = text_size(fitted)
    step = max(1, min(TRIM_STEP, budget // 8))
    goal = -(-max(0, total - budget) // step) * step  # overflow rounded up, so the cut holds still
    dropped = 0
    for index, message in enumerate(fitted):
        if dropped >= goal:
            break
        if message.get("role") != "system" and index not in protected:
            kept.remove(index)
            size = len(content_text(message.get("content")))
            dropped += size
            total -= size
    for index in live:
        if total <= budget:
            break
        size = len(content_text(fitted[index].get("content")))
        shortened = _clip_message(fitted[index], min(size, max(LIVE_FLOOR, size - (total - budget))))
        total -= size - len(content_text(shortened.get("content")))
        fitted[index] = shortened
    # Once dispensable history is gone, shorten the system's excess grounding
    # context. Normal 64K budgets leave room for its instruction prefix/checkpoint
    # and two individually capped live turns. Multiple system messages share it.
    for index in kept:
        if total <= budget:
            break
        message = fitted[index]
        if message.get("role") == "system":
            size = len(content_text(message.get("content")))
            # Reuse a stable prefix across long chains of protected receipts. Never
            # round away the instruction prefix or a checkpoint that still fits.
            overflow = total - budget
            chunk = max(1, step // 2)
            cut = -(-overflow // chunk) * chunk
            text = content_text(message.get("content"))
            start = text.find(CONTINUITY_START)
            end = text.find(CONTINUITY_END, start) if start >= 0 else -1
            reserve = LIVE_FLOOR
            if end >= 0:
                reserve += end + len(CONTINUITY_END) - start + len(OMITTED)
            shortened = _clip_message(message, max(0, min(size - overflow, max(reserve, size - cut))))
            total -= size - len(content_text(shortened.get("content")))
            fitted[index] = shortened
    # Only exceptional tiny budgets reach this path. Preserve the current request
    # ahead of a newer tool receipt; never resurrect overflow to keep N turns.
    for index in sorted(protected - anchors, key=lambda i: (i == current, i not in live)):
        if total <= budget:
            break
        size = len(content_text(fitted[index].get("content")))
        shortened = _clip_message(fitted[index], max(0, size - (total - budget)))
        total -= size - len(content_text(shortened.get("content")))
        fitted[index] = shortened
    return [fitted[i] for i in kept]
