# @nova: After a reply without a tool call on a job, deliver it and have Nova say DONE or take the next step in the same turn.
# Last updated: 2026-12-29 10:28:02
"""Let Nova, not the end of a message, decide when a job is finished.

A reply without a tool call ends the turn, and nothing runs after a turn ends. On 2026-12-27 two jobs
stopped that way, on "give me a bit" and on "reading the actual file now". Recognising the wording does
not scale, so her words are delivered and she is then asked. The wording only picks how firmly.
Pure logic: no I/O, no model.
"""
import re

MAX_IDLE = 2  # questions in a row without a tool call between them; then her last reply stands as final

_WORK = (r"build|write|make|fix|edit|run|render|test|start|create|implement|change|update|patch|"
         r"open|draw|split|export|finish|do|check|read|look|verify|inspect|try")
_LATER = re.compile(
    r"\bgive me (?:a|one|another|some|\d+) (?:bit|minute|min|second|sec|moment|hour|time|few)s?\b"
    r"|\b(?:i'?ll|i will|i'm going to|i am going to)\s+(?:\w+\s+){0,2}?"
    r"(?:come back|be back|get back to you|report back|circle back|return with|let you know (?:when|once|as soon))"
    r"|\b(?:hang tight|stand by|back in a (?:bit|minute|moment|few)|more (?:soon|shortly))\b"
    rf"|\blet me (?:\w+ )?(?:{_WORK})\b"
    r"|\b(?:i'?ll|i will|i'm going to|i am going to|i'm about to|next,? i(?:'ll| will)?|now i(?:'ll| will)?)\s+"
    rf"(?:now\s+|then\s+|go\s+|actually\s+|start\s+(?:by\s+)?)*(?:{_WORK})\b", re.I)
# These endings hand the turn to someone else, so stopping is right.
_WAITING = re.compile(
    r"\?\s*$"
    r"|\b(?:if you(?:'d)? (?:want|like|say|approve)|when(?:ever)? you(?:'re| are)? (?:ready|say)|once you|"
    r"until you|unless you|your call|say the word|let me know|waiting (?:on|for) you|"
    r"i need (?:you|cole|your)|i'?m blocked|i am blocked|blocked (?:on|by)|i can'?t (?:continue|go further|proceed))\b",
    re.I)

CONTINUE = (
    "[System] Your update was delivered. Nothing runs after this turn ends, so work you leave for later "
    "will not happen. Take the next step of the job now with one tool call. If something stops you, name "
    "exactly what it is and what you tried.")
ASK = (
    "[System] Your message was delivered. Is every part of the job finished, or are you waiting for an answer? "
    "Finished means you have seen the result on a screen or in a receipt. "
    "Then reply with exactly DONE. If any part is still open, take the next step now with one tool call. "
    "Do not repeat or summarise what you already sent. This answer is private. Only if something you sent is "
    "wrong, reply with just the correction, starting with Correction:.")
WORDS_ONLY = (
    "[System] That was private, and no tool ran. If you stop here, whatever is still open stays undone. "
    "If every part is finished, reply with exactly DONE. If not, take the next step now with one tool call. "
    "If something stops you, say exactly what it is and what you tried. That answer will be delivered.")


def _ending(text, sentences=3):
    parts = [p for p in re.split(r"(?<=[.!?])\s+|\n+", (text or "").strip()) if p.strip()]
    return " ".join(parts[-sentences:])


def leaves_work_for_later(text):
    """True when the end of a reply promises work instead of doing it, handing it over or being blocked."""
    end = _ending(text)
    return bool(end and _LATER.search(end) and not _WAITING.search(end))


def is_done(text):
    return bool(re.fullmatch(r"[\s\W]*done[\s\W]*", text or "", re.I))


class FollowThrough:
    """One per turn. Bounded: idle questions are capped, and the normal tool-loop limit still applies."""

    def __init__(self):
        self.asked = False  # the last thing she was sent is one of the questions above
        self.question = ""  # which one
        self._idle = 0
        self._tools_seen = 0

    def is_private(self, text, tools_done):
        """Is this her answer to the question above, not something for the person?

        DONE alone always is. After ASK, words without any new work are too: on 2026-12-28 "He asked two things
        and got both. DONE" and "There isn't one, and I'd rather tell you that than invent one" were sent to him.
        A correction is for him. So is what follows new work, and what she says when a promise could not be kept."""
        if not self.asked or not (text or "").strip():
            return False
        if is_done(text):
            return True
        if re.match(r"[\s\W]*correction\b", text, re.I) or tools_done != self._tools_seen:
            return False
        return self.question == ASK or is_done([line for line in text.splitlines() if line.strip()][-1])

    def words_only(self, text, *, loops_left):
        """The second question, when she answered ASK in words: neither DONE nor a step. None ends the turn.

        A private reply describing the next step must not silently strand the job."""
        said = [line for line in (text or "").splitlines() if line.strip()]
        if self.question != ASK or not said or is_done(said[-1]) or self._idle >= MAX_IDLE or loops_left < 2:
            return None
        self._idle += 1
        self.question = CONTINUE  # words after this one are her report and are delivered
        return WORDS_ONLY

    def next_message(self, text, *, asked_to_act, tools_forbidden, tools_done, loops_left, spoken=False):
        """The question to send after delivering `text`, or None when the turn should end."""
        if tools_done > self._tools_seen:
            self._idle, self._tools_seen = 0, tools_done
        # "Do you want me to tick it, or leave it? Mine's the second." is a question too (2026-12-29).
        waiting = bool(_WAITING.search(_ending(text, 1)) or re.search(r"\byou\b[^.!?]*\?", _ending(text, 2), re.I))
        promised = leaves_work_for_later(text)
        if (tools_forbidden or loops_left < 2 or self._idle >= MAX_IDLE or not (text or "").strip()
                or not (tools_done or (asked_to_act and promised)) or (waiting and not promised)):
            return None
        if spoken and not promised:  # speech cannot spare a generation to confirm a finished answer
            return None
        # She was already asked and answered in words with no promise: that is her final report.
        if self.asked and self._idle and not promised:
            return None
        self._idle += 1
        self.asked = True
        self.question = CONTINUE if promised else ASK
        return self.question
