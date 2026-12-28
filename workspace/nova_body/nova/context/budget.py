# @nova: Fit text context without losing the current request or persisted task checkpoint to tool-output clipping.
# Last updated: 2026-12-29 07:59:49
"""Pure budget estimation. Text and pictures are both counted; exact tokenizer costs remain provider-dependent."""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))
from copy import deepcopy
from nova.runtime.conversation import ANCHOR; from nova.runtime.conversation import BODY_RECORD; from nova.runtime.conversation import RECEIPT_ANCHOR
import base64
import json
import re
import struct

CONTINUITY_START = "--- TASK CONTINUITY ---"
CONTINUITY_END = "--- END TASK CONTINUITY ---"
LIVE_FLOOR = 12000  # live context gives way before identity text, but keeps its clock and tasks
LIVE_END = "[End System Live Context]"
# Old history leaves in steps this large. This runs before every provider call: dropping just enough
# each time moved the cut on every tool step, and llama.cpp then re-read the whole prompt (~40 s).
TRIM_STEP = 12000
# A long job keeps its newest steps whole. Older ones become one line each, this many at a time, so the
# start of the job stays the same between steps and is not read again.
KEEP_STEPS, FOLD_STEPS, FOLDED_LINES = 4, 4, 40
CHARS_PER_TOKEN = 3.4
# Text the body adds with the user role. Never a person's words.
INTERNAL = ("[System ", "[System:", "[System]", "[Runtime]", "Screenshot from ",
            "[Your witness", "[reach_watcher", "[The cloud arbiter",
            "[The witness raised a concern")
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


def _picture_size(part):
    """A picture's cost in the same unit as text. The local model reads one token per 32x32 pixels."""
    width, height = 1600, 900
    try:
        head = base64.b64decode(part["image_url"]["url"][:160].split(",", 1)[1][:64])
        if head.startswith(b"\x89PNG"):
            width, height = struct.unpack(">II", head[16:24])
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, struct.error):
        pass
    return int(-(-width // 32) * -(-height // 32) * CHARS_PER_TOKEN)


def _pictures(message):
    content = message.get("content")
    return [part for part in content if isinstance(part, dict) and part.get("type") == "image_url"] \
        if isinstance(content, list) else []


def message_size(message):
    return len(content_text(message.get("content"))) + sum(map(_picture_size, _pictures(message)))


def _folded(groups):
    """What is left of old steps: what she wrote, what she did, how it ended."""
    lines, warnings, before = [], [], ""
    for group in groups:
        for message in group:
            text = content_text(message.get("content"))
            if message.get("role") == "assistant":
                said = " ".join(re.split(r'\{\s*"tool"|```|<tool_call|<function', text)[0].split())
                before = "" if said.startswith("[") else said[:140]
            elif message.get(RECEIPT_ANCHOR):
                try:
                    fact = json.loads(text.split("\n")[1])
                except (IndexError, ValueError) as exc:
                    raise ValueError("Cannot shorten an unreadable action receipt") from exc
                if not isinstance(fact, dict) or not fact.get("tool"):
                    raise ValueError("Cannot shorten an unreadable action receipt")
                if fact.get("ok") is not True:
                    warnings.append((len(lines), str(fact.get("tool"))[:80], str(fact.get("status"))[:32]))
                lines.append(f"- {fact.get('tool')} {str(fact.get('args_preview'))[:140]} -> {fact.get('status')}"
                             + (f'. You wrote: "{before}"' if before else ""))
                before = ""
    from collections import Counter
    older = len(lines) - FOLDED_LINES
    counts = Counter((tool, status) for pos, tool, status in warnings if pos < older)
    caution = ", ".join(f"{tool} {status} x{n}" for (tool, status), n in counts.most_common(8))
    return {"role": "user", RECEIPT_ANCHOR: True, "content":
            f"[System] Earlier steps of this same job, shortened ({len(lines)}). They already ran. What you wrote "
            "then proves nothing, and their pictures are gone: look again if you need to know what is there now.\n"
            + (f"- ({older} still earlier steps are only in the Tools tab)\n" if older > 0 else "")
            + (f"- Earlier attempts without confirmed success include {caution}. Verify before repeating.\n" if caution else "")
            + "\n".join(lines[-FOLDED_LINES:])}


def fold_steps(messages, budget):
    """Shorten the oldest finished steps of a long job when the prompt no longer fits.

    On 2026-12-29 pictures were not counted and nothing of a running job ever left the prompt, so about
    thirteen full looks would have ended any job. A person's words, the newest steps and the last picture stay."""
    first = next((i for i, m in enumerate(messages) if m.get(RECEIPT_ANCHOR)), None)
    over = sum(map(message_size, messages)) - budget
    if first is None or over <= 0:
        return messages
    while first and messages[first].get("role") != "assistant":
        first -= 1
    starts = [i for i in range(first, len(messages)) if messages[i].get("role") == "assistant"]
    last_picture = max((i for i, m in enumerate(messages) if _pictures(m)), default=None)

    def foldable(index):
        message = messages[index]
        return (index != last_picture and not message.get(ANCHOR) and not _is_live(message)
                and (message.get("role") == "assistant" or message.get(RECEIPT_ANCHOR) or (
                    message.get("role") == "user" and content_text(message.get("content")).startswith(INTERNAL))))

    # Search block boundaries instead of re-reading every prior receipt on
    # every block. Never expand an already short prompt.
    low, high = 1, (len(starts) - KEEP_STEPS) // FOLD_STEPS
    result, best = messages, 0
    while low <= high:
        block = (low + high) // 2
        end = starts[block * FOLD_STEPS]
        gone = [messages[i] for i in range(first, end) if foldable(i)]
        note = _folded([gone])
        saving = sum(map(message_size, gone)) - message_size(note)
        if saving >= over or (best < over and saving > best):
            kept = [messages[i] for i in range(first, end) if not foldable(i)]
            result = messages[:first] + [note] + kept + messages[end:]
            best = saving
        if saving >= over:
            high = block - 1
        else:
            low = block + 1
    return result


def prompt_char_budget(ctx_limit=65536, max_output=16384, prompt_max=174000):
    # Keep the established 3.4 chars/token estimate, with 4096 tokens for template,
    # estimation error and other overhead. This is not exact tokenizer accounting.
    tokens = int(ctx_limit) - int(max_output) - 4096
    if tokens <= 0:
        raise ValueError("Context window must exceed output reserve plus 4096 tokens")
    return min(int(prompt_max), int(tokens * CHARS_PER_TOKEN))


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
    actual = [i for i in users if not content_text(messages[i].get("content")).startswith(INTERNAL)]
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
    fitted = fold_steps(fitted, budget)
    current = _current_request(fitted)
    newest = next((i for i in range(len(fitted) - 1, -1, -1)
                   if fitted[i].get("role") != "system" and not _is_live(fitted[i])), None)
    anchors = {i for i, m in enumerate(fitted) if m.get(ANCHOR) or m.get(RECEIPT_ANCHOR)}
    if any(m.get(RECEIPT_ANCHOR) for m in fitted):
        # The second history cut can otherwise discard the only remaining image
        # when several text actions follow it. Keep the image and its label together.
        last_image = next((i for i in reversed(range(len(fitted))) if _pictures(fitted[i])), None)
        if last_image is not None:
            anchors.add(last_image)
    if sum(message_size(fitted[i]) for i in anchors) > budget:
        raise ValueError("Accepted conversation requests and completed-action records exceed the context budget; none were silently discarded")
    live = [i for i, m in enumerate(fitted) if _is_live(m)]
    protected = {i for i in (current, newest) if i is not None} | anchors | set(live)
    kept = list(range(len(fitted)))
    total = sum(map(message_size, fitted))
    # A running job needs room soon again, and every cut here means reading the whole prompt anew.
    trim = TRIM_STEP * (2 if any(m.get(RECEIPT_ANCHOR) for m in fitted) else 1)
    step = max(1, min(trim, budget // 8))
    goal = -(-max(0, total - budget) // step) * step  # overflow rounded up, so the cut holds still
    dropped = 0
    for index, message in enumerate(fitted):
        if dropped >= goal:
            break
        if message.get("role") != "system" and index not in protected:
            kept.remove(index)
            size = message_size(message)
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
