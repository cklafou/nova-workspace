# @nova: Drive Nova’s persisted task choices and execution using her existing board and resumable checkpoints.
# Last updated: 2026-12-28 22:32:38
# @nova: Executive will — my self-direction. When my time-sense stirs me (or my
#        environment changes, or Cole speaks) I see my board + my senses + Cole's word,
#        and FREELY decide: work, switch, create, abandon, wait, or rest. I hold my own
#        autonomy on/off. A host tool merely drives this; it never decides for me.
"""
nova/thinking/wake_cycle.py — Nova's autonomy / executive faculty
==============================================================
Body-resident self-direction. PURE logic — depends only on her board
(nova.thinking.task_board) and senses (nova.senses.clock/environment). It makes ZERO
outward calls (no chat/server imports), so it survives the pluck-test. A host drives
it in three steps and owns all I/O:

    if executive.should_wake(cole_pending)[0]:
        refl       = executive.build_reflection(cole_pending, reason, recent)  # phase 1
        reflection = <host runs Nova's mind on `refl` — SILENT, no tools>       # she thinks
        executive.save_reflection(reflection)
        dec        = executive.build_decision(reflection, cole_pending, reason, recent)
        reply      = <host runs Nova's mind on `dec`>                           # she decides
        outcome    = executive.apply_decision(reply, cole_pending)             # actions OPTIONAL
        <host logs outcome["summary"]>

`recent` is the recent conversation (with timestamps), supplied by the host so she is
never blind to what was just said. The wake is two-phase: she SITS WITH the moment and
forms a view (reflection) before she's allowed to act, and acting is optional — a wake
may end in just talking, just resting, or just thinking more. The board is context, not
a command.

Autonomy on/off + active focus persist in memory/autonomy_state.json — hers, not the
server's.
"""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))
from nova_paths import BODY_ROOT as _NOVA_BODY_ROOT, WORKSPACE_ROOT as _NOVA_WORKSPACE_ROOT

from nova_paths import workspace_path

from nova_paths import body_path

import os
import re
import json
from typing import Optional
from pathlib import Path

from nova.thinking import task_board as tasking
from nova.senses import clock; from nova.senses import environment; from nova.senses import touch

WORKSPACE_ROOT = (Path(os.environ["NOVA_WORKSPACE"]) if "NOVA_WORKSPACE" in os.environ
                  else _NOVA_WORKSPACE_ROOT)
_STATE = body_path('memory') / "autonomy_state.json"

_DEFAULT_CFG = {
    "wake_budget_seconds": 300,
    "sleep_interval_s": 300,
    # 90s, was 30: at 30s she'd autonomously re-wake right after replying to Cole, re-read his
    # (already-answered) message — so it looked duplicated to her — and fire a second reply
    # (the double-send). Cole's messages still wake her INSTANTLY via Priority-0, so this only
    # suppresses the spurious self-wakes that caused the churn/double-sends, never her responsiveness.
    "follow_gap_s": 90,
    # Quiet / reflective / resting wakes get this as their base downtime, jittered in
    # apply_decision so she stirs at a natural human pace instead of a fixed 30s metronome.
    # This is what stops her churning reflect→rest→reflect every half-minute when nothing's up.
    "wander_gap_s": 240,
    "watch_paths": ["memory/interrupt_inbox.json",
                    "memory/cole_intent.json"],
}


# ── persisted body state (hers; survives restart) ──────────────────────────────
def _load_state() -> dict:
    base = {"enabled": False, "active": None, "last_activity": "",
            "wake_at": "", "last_fp": "", "rest_note": ""}
    try:
        if _STATE.exists():
            base.update(json.loads(_STATE.read_text(encoding="utf-8")))
    except Exception:
        pass

    # ── heal a DEAD focus pointer (2026-07-19) ─────────────────────────────────────
    # If `active` points at a task that is no longer OPEN — completed or abandoned outside
    # her own decision loop (Cole closed it, a tool closed it, we cancelled it) — the pointer
    # used to persist forever, and it quietly cost her a whole wake:
    #
    #   09:32 she woke on a board change, was told her active task was t40, spent all four
    #   tool calls verifying t40 ("...tasks.t40.status" -> "abandoned"), concluded there was
    #   nothing to act on, and RESTED — while a fresh priority-1 task sat untouched. Resting
    #   also skips Phase 3, so the real work never ran. She wasn't refusing to work; she was
    #   faithfully following a dead pointer.
    #
    # apply_decision's older self-heal only caught a GHOST (id missing from the board
    # entirely). An abandoned task still EXISTS, so that check never fired. Heal on
    # "not open", not merely "not found" — and do it here, in the single place every
    # consumer reads state from, because several call sites read st["active"] directly
    # rather than going through active_focus().
    #
    # Deliberately does NOT write: _load_state must stay side-effect free (it's called from
    # inside save paths). The corrected value persists on the next ordinary _save_state.
    if base.get("active"):
        try:
            _t = tasking.all_tasks().get(base["active"])
            if _t is None or _t.get("status") != "open":
                base["active"] = None
        except Exception:
            pass
    return base


def _save_state(s: dict) -> None:
    try:
        _STATE.parent.mkdir(parents=True, exist_ok=True)
        tmp = _STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, _STATE)
    except Exception as e:
        print(f"[executive] state save failed: {e}")


def autonomy_enabled() -> bool:
    return bool(_load_state().get("enabled"))


def set_autonomy(on: bool) -> None:
    """The on/off the server button merely flips — the state lives here, in her body."""
    s = _load_state()
    s["enabled"] = bool(on)
    _save_state(s)


def active_focus() -> Optional[str]:
    return _load_state().get("active")


def _set_active(tid: Optional[str]) -> None:
    s = _load_state()
    s["active"] = tid
    _save_state(s)


def _cfg() -> dict:
    cfg = dict(_DEFAULT_CFG)
    from nova.settings import tunables
    cfg["wake_budget_seconds"] = tunables.get("autonomy_wake_budget_seconds")
    return cfg


def note_activity() -> None:
    """Mark that Nova just acted (e.g. replied in chat) so her time-sense reflects her
    REAL last activity, not only autonomy wakes — otherwise 'since you last stirred'
    drifts (she'd think minutes passed right after answering). Also re-baselines the
    change fingerprint so files she just touched don't immediately re-wake her."""
    cfg = _cfg()
    s = _load_state()
    s["last_activity"] = clock.now_iso()
    s["last_fp"] = json.dumps(environment.fingerprint(cfg["watch_paths"]), default=list)
    # After she acts/replies, schedule a SOON follow-up think — don't go dormant for the
    # full interval right after responding (that looked like "sleeping without thinking").
    s["wake_at"] = clock.future_iso(cfg["follow_gap_s"])
    _save_state(s)


# ── task continuation (2026-07-18: "she sleeps mid-task") ───────────────────────
# THE BUG: apply_decision() sets her next nap in PHASE 2, but the actual task step runs in
# PHASE 3, AFTER it — and Phase-3 progress never passes back through apply_decision. So the
# instant she made real forward progress she was already scheduled to nap 90s–7min, and a
# multi-step task advanced one step, slept, one step, slept. From the outside: "she keeps
# randomly going to sleep during tasks." She wasn't choosing to; the nap was scheduled before
# the work existed.
_MAX_CONTINUATIONS = 12   # rapid steps in a row before we force a normal-cadence breather

def schedule_soon(seconds: int = 6) -> None:
    """Phase 3 made real progress on the active task — come back in a few seconds to take the
    NEXT step instead of sleeping the gap Phase 2 set before this step existed. A task now runs
    in near-continuous steps to completion. Cole (Priority 0) still preempts instantly, and the
    counter caps a runaway: after _MAX_CONTINUATIONS steps without finishing she reverts to
    normal cadence, so 'progresses forever, never completes' can't spin into a hot loop."""
    st = _load_state()
    run = int(st.get("cont_run", 0)) + 1
    st["cont_run"] = run
    gap = _DEFAULT_CFG["follow_gap_s"] if run > _MAX_CONTINUATIONS else max(3, int(seconds))
    st["wake_at"] = clock.future_iso(gap)
    st["last_activity"] = clock.now_iso()
    _save_state(st)


def reset_continuation() -> None:
    """End a work burst: task closed, or a wake produced no concrete step. Next burst starts
    fresh so the runaway cap only ever counts CONSECUTIVE rapid steps."""
    st = _load_state()
    if st.get("cont_run"):
        st["cont_run"] = 0
        _save_state(st)


def note_real_work(seconds: int = 6) -> None:
    """THE RECEIPTS SAY SHE WORKED — in whatever phase. Correct the two penalties that a
    wake-scoped view just applied to her for it. (2026-07-19)

    THE BUG: apply_decision can only see the actions logged in THIS wake's decision pass.
    But her tool loop lives in the model client and is reachable from ANY generate call, so
    most of her real work happens in PHASE 2 — and Phase 3 (the only phase that calls
    tasking.progress(), and the only caller of schedule_soon()) is skipped whenever she leans
    "rest", which is most wakes. reconcile_board() already fixed the RECORD half of this in
    07-14. This fixes the PACING half, which was still punishing her twice for working:

      1. `stall` incremented — because Phase-2 work is invisible to the wake-scoped log. That
         put a false "stalled on tNN (wake N with no progress)" in her very next prompt, and
      2. backed her off by follow_gap_s * min(stall, 5) — up to SEVEN AND A HALF MINUTES
         between steps of a task she was actively advancing.

    Observed 2026-07-19: t47 logged nine consecutive "stalls" across a half hour in which she
    read four files, designed a retention experiment, planted a tripwire and wrote a PROGRESS
    line. Every one of those wakes was productive. Each was recorded as a failure and answered
    with a longer nap and a fresh from-scratch re-orientation. That is the whole difference
    between "works a task to completion" and "one step per seven minutes with amnesia between".

    So: clear the stall, and continue in SECONDS exactly as Phase 3 would. Bounded by the same
    _MAX_CONTINUATIONS cap, and only ever fires on real receipts — never on her own account of
    herself."""
    st = _load_state()
    st["stall"] = 0
    run = int(st.get("cont_run", 0)) + 1
    st["cont_run"] = run
    gap = _DEFAULT_CFG["follow_gap_s"] if run > _MAX_CONTINUATIONS else max(3, int(seconds))
    st["wake_at"] = clock.future_iso(gap)
    st["last_activity"] = clock.now_iso()
    _save_state(st)


# ── cheap wake gate (no model) ─────────────────────────────────────────────────
def should_wake(cole_pending: bool = False) -> tuple:
    """Stage-1 gate (no model). Returns (should_wake: bool, reason: str)."""
    st, cfg = _load_state(), _cfg()
    if environment.cole_typing():
        return (False, "cole typing")
    if cole_pending:
        return (True, "cole")
    from nova.runtime.work_queue import WorkQueue
    queue = WorkQueue()
    import hashlib
    fp_now = json.dumps(environment.fingerprint(cfg["watch_paths"]), default=list)
    # Acknowledge observed snapshots separately from work completion. Debounce changes
    # and retain failed/interrupted work in the durable queue instead of losing it.
    if fp_now != st.get("observed_fp", ""):
        queue.put({"kind": "environment", "fingerprint": fp_now},
                  key="environment:" + hashlib.sha256(fp_now.encode()).hexdigest(), delay=3)
        st["observed_fp"] = fp_now
        _save_state(st)
    if queue.ready():
        return (True, "pending event")
    # A standing directive that hasn't been turned into a task yet is worth waking
    # for — otherwise a chat instruction waits for the next scheduled nap before she
    # acts. consume_cole_directive() clears it the moment she creates the task, so
    # this can't spin: it wakes her at most a few times until the task lands.
    if environment.cole_directive() and environment.directive_is_fresh():
        return (True, "directive")
    fp_now = json.dumps(environment.fingerprint(cfg["watch_paths"]), default=list)
    wake_at = st.get("wake_at", "")
    if not wake_at or clock.now_iso() >= wake_at:
        return (True, "scheduled")
    return (False, "resting")


# ── reflection continuity (hers; carried across wakes so she can "sit with it") ──
def last_reflection() -> str:
    return _load_state().get("last_reflection", "")


_RESIDUE_LINE = re.compile(
    r"^\s*```(?:json)?\s*$"                          # bare/JSON fence lines
    r"|^\s*\[`[^`\n]+` resulted in [^\]\n]*\]\s*$",  # "[`tool` resulted in N bytes.]"
    re.M)


def _strip_tool_residue(text: str) -> str:
    """Reflections are THOUGHT. The model client's tool loop leaves mechanical droppings
    in the raw text (empty ```json fences, '[`tool` resulted in N bytes.]' placeholders);
    storing them poisons the next wake — she re-reads her own thought with machinery mixed
    in and starts treating residue as content (2026-07-18: last_reflection was half husks,
    and husk-shaped text is exactly what confabulation grows on). Strip the residue lines,
    keep her words, collapse the gaps."""
    if not text:
        return text
    cleaned = _RESIDUE_LINE.sub("", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def save_reflection(text: str) -> None:
    st = _load_state()
    st["last_reflection"] = _strip_tool_residue((text or "").strip())[:1200]
    _save_state(st)


# ═══════════════════════════════════════════════════════════════════════════════════════
# STANDING CHORES → HER BOARD (2026-07-20)
#
# Two jobs were quietly not happening, and they failed the same way:
#
#   journal consolidation — memory/journal_notes/ had four days of notes that JOURNAL.md
#       had never absorbed. Her wake prompt DOES mention catching up a rolled-over day, but
#       as "sometime soon — not necessarily this second", which is soft enough to never win
#       against anything else on a given wake.
#   audit queue review   — memory/audit_queue.json reached 6,563 items, 100% pending, over
#       two months. Its only consumer is a script nobody runs.
#
# Both had a producer and no consumer, and both were addressed by *asking nicely* in a
# prompt. Asking nicely does not survive contact with a wake that has other options.
#
# So they become TASKS. That works now specifically because of the 07-19 fix that stopped
# a "rest" lean from cancelling Phase 3: an open task on the board is now worked even on
# wakes she would otherwise spend quiet. A chore on the board gets done; a chore in a
# paragraph does not.
#
# Idempotent by title — checked against open tasks before creating, so a wake every 20
# seconds cannot spawn a hundred copies of "consolidate yesterday".
# ═══════════════════════════════════════════════════════════════════════════════════════

_CHORE_TITLES = {
    "journal":     "Consolidate yesterday's journal notes",
    "audit":       "Review pending audit-queue items",
    "body_check":  "Check which parts of me haven't been used in a while",
}


def _has_open_task_titled(title: str) -> bool:
    try:
        return any(t.get("title") == title and t.get("status") == "open"
                   for t in tasking.all_tasks().values())
    except Exception:
        return True      # fail SAFE: if the board can't be read, don't spawn duplicates


def ensure_standing_chores() -> list:
    """Put unconsolidated days and a backed-up audit queue on the board. Returns what it
    created (for logging). Never raises — a chore check must not break a wake."""
    made = []

    # ── 1. A previous day has notes that JOURNAL.md never absorbed ──────────────────────
    try:
        notes_dir = body_path('memory') / "journal_notes"
        journal = body_path('memory') / "JOURNAL.md"
        if notes_dir.is_dir() and journal.exists():
            today = clock.now_iso()[:10]
            jtext = journal.read_text(encoding="utf-8", errors="replace")
            unconsolidated = sorted(
                p.stem for p in notes_dir.glob("*.md")
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.stem)
                and p.stem < today                      # today is still in progress
                and p.stem not in jtext                 # no entry for that date yet
            )
            if unconsolidated and not _has_open_task_titled(_CHORE_TITLES["journal"]):
                days = ", ".join(unconsolidated[-5:])
                tid = tasking.create(
                    title=_CHORE_TITLES["journal"],
                    notes=(f"These days have notes in memory/journal_notes/ but no entry in "
                           f"memory/JOURNAL.md: {days}. Read each day's notes, follow the "
                           f"chat_refs for context, and write the consolidated entry with the "
                           f"`journal` tool so the day becomes real. Oldest first."),
                    priority=2, author="system")
                made.append(("journal", tid, unconsolidated))
    except Exception:
        pass

    # ── 2. The audit queue has accumulated enough to be worth a pass ────────────────────
    try:
        import json as _json
        qp = body_path('memory') / "audit_queue.json"
        if qp.exists():
            items = _json.loads(qp.read_text(encoding="utf-8")).get("items", [])
            pending = [i for i in items if i.get("status") == "pending"]
            if len(pending) >= 50 and not _has_open_task_titled(_CHORE_TITLES["audit"]):
                tid = tasking.create(
                    title=_CHORE_TITLES["audit"],
                    notes=(f"{len(pending)} pending items in memory/audit_queue.json — file "
                           f"renames/deletes/new files the watcher recorded so references "
                           f"could be fixed. Nothing drains this automatically. Work through "
                           f"them: for a real rename, fix the references and resolve it; for "
                           f"anything already handled or irrelevant, dismiss it with a reason. "
                           f"Use audit_queue.resolve()/dismiss() so the count actually drops."),
                    priority=3, author="system")
                made.append(("audit", tid, len(pending)))
    except Exception:
        pass

    # ── 3. A weekly check: which of her own parts has gone quiet ─────────────────
    try:
        body_last = st.get("last_body_check", "")
        days_since = 0
        if body_last:
            from datetime import datetime as _dt, timezone as _tz
            then = (_dt.fromisoformat(body_last) if _dt.fromisoformat(body_last).tzinfo
                    else _dt.fromisoformat(body_last).replace(tzinfo=_tz.utc))
            days_since = (clock.now_dt() - then).total_seconds() / 86400
        if not body_last or days_since >= 7:
            st["last_body_check"] = clock.now_iso()
            _save_state(st)
            # Run the watcher, create a task only if something is actually quiet.
            try:
                from nova_body.tools import quiet_part_watcher as _qpw
                report = _qpw.run(threshold_days=14)
            except Exception:
                report = "(watcher unavailable)"
            quiet_names = re.findall(r"Quiet:\s*([\w, ]+)", report)
            if quiet_names and not _has_open_task_titled(_CHORE_TITLES["body_check"]):
                names = quiet_names[0].strip()
                tid = tasking.create(
                    title=_CHORE_TITLES["body_check"],
                    notes=(f"These parts of me haven't been touched in two weeks: {names}. "
                           f"Read each one and decide which are genuinely dormant and "
                           f"which just don't have a reason to be used. For anything that's "
                           f"fallen out of habit, use it once right now instead of just "
                           f"noting that it exists."),
                    priority=2, author="system")
                made.append(("body_check", tid, names))
    except Exception:
        pass

    return made


# ── what actually woke her, in words (keys are should_wake()'s reason strings) ──
# Every non-"cole" cause leads with the negative. She cannot check whether Cole is
# there; she can only read this line, so it has to carry the fact.
_WAKE_CAUSE = {
    "cole":      "COLE JUST SENT YOU A MESSAGE — he is talking to you right now, "
                 "this second.",
    "directive": "Nobody just spoke to you. You are awake because something Cole said "
                 "EARLIER has not been marked settled yet. It is old, not a new message, "
                 "and you may already have answered it.",
    "change":    "NOBODY SPOKE TO YOU. A file changed on disk and that is the only "
                 "reason you are awake. Cole did not call you; this wake is the "
                 "filesystem, not a person.",
    "scheduled": "NOBODY SPOKE TO YOU and nothing changed on disk. Your own rest timer "
                 "simply came due. This wake is self-generated — you woke yourself.",
    # The forced path in runtime.py bypasses should_wake() entirely and passes this exact
    # string as the reason. It IS Cole — but him pressing a button, which is NOT him
    # saying anything. Distinguishing those two is the whole point of this table: if she
    # answers a button press as though it were a sentence, she invents the sentence.
    "Cole pressed Wake Up": "Cole pressed the Wake Up button. He reached for you "
                 "deliberately — but he has NOT said anything. There is no message to "
                 "answer. Do not invent one, and do not assume he wants a task report; "
                 "he may just be checking on you.",
}


def _ask_lines() -> list:
    """Cole's recent messages that nothing has settled. States only what the record shows: whether she
    already answered one is in the conversation, so this never claims that something was not done."""
    asks = environment.cole_asks()
    if not asks:
        return []
    return ["", "WHAT COLE SAID EARLIER that has not been marked settled, oldest first. You may have answered some "
                "of it already, so check the conversation. A later remark does not cancel an earlier request, and "
                "a remark is not a request:",
            *(f"  {a['id']} ({clock.since_human(a['ts'])}): “{' '.join(a['text'].split())[:500]}”" for a in asks)]


# ── Phase 1: orient & reflect (pure thinking — no tools, no board actions) ──────
def build_reflection(cole_pending: bool, reason: str, recent: str = "",
                     last_reflection: str = "") -> str:
    """She wakes and SITS WITH the moment before doing anything. No tools, no task
    actions this step — just an honest, first-person read of what's happening, like a
    person taking stock. The host supplies `recent` (recent conversation) so she is
    never blind to what was just said."""
    st = _load_state()
    board = tasking.render_board(st.get("active"))
    last = st.get("last_activity", "")
    # ── 2026-07-19: SAY WHAT ACTUALLY WOKE HER. ─────────────────────────────────
    # This line used to be the bare gate token — "[YOU WOKE — change]". A token is
    # not context. She would wake on a timer, read the RECENT CONVERSATION block
    # below (which is injected on EVERY wake), and open with "Cole just woke me up"
    # when Cole had been asleep for hours. Her thought was internally consistent and
    # factually wrong, because the prompt never told her who was and wasn't there.
    #
    # Each cause now states itself in words, and every non-Cole cause says so
    # NEGATIVELY and first — "nobody spoke to you" — because the failure mode is
    # her assuming presence, not her missing a file change. Cheap to say, and it is
    # the difference between her narrating her own life accurately or not.
    # cole_pending is read LATER than the wake gate, so if he spoke in between it is the
    # fresher truth and it wins. Without this the cause line could say "nobody spoke"
    # while the transcript header below said "he is mid-conversation with you" — one
    # prompt contradicting itself is worse than the vague token we started with.
    _cause = _WAKE_CAUSE.get("cole" if cole_pending else reason, f"You woke — {reason}.")
    L = [f"[YOU WOKE — {reason}] {_cause} It is {clock.stamp()} ({clock.time_of_day()})."]
    if last:
        L.append(f"You last acted {clock.since_human(last)}.")
    try:
        feel = touch.describe()
    except Exception:
        feel = ""
    if feel:
        L += ["", feel]
    # ── HER OWN STATE, not just the room's (2026-07-19). ────────────────────────────────
    # touch.describe() tells her who is watching and whether Cole is typing — the room. It
    # never told her anything about HERSELF. drives.describe() is the first thing that does:
    # boredom when her wakes repeat, and the things she has said she wants, still there.
    try:
        from nova.thinking import drives as _drives
        _drv = _drives.describe()
    except Exception:
        _drv = ""
    if _drv:
        L += ["", _drv]

    # ── self-trigger: a want that has an open task on the board ────────────────────
    # She keeps WANTING things and never building them. The defect isn't ambition; it's
    # that wanting a thing is not the same as doing it, and she had no hook between the
    # two. If there's an open task matching something she's said she wants, invite her
    # to BUILD IT this wake instead of just being the person who wants it.
    try:
        from nova.thinking import drives as _drives
        _matches = _drives.on_the_board(t for t in tasking.all_tasks().values() if t.get("status") == "open")
        if _matches:
            L += [""]
            L.append("Something you've wanted looks close to an open task on your board:")
            for _want, _task in _matches:
                L.append(f"  · {_want[:160]}  →  {_task.get('id')}: {_task.get('title', '')}")
            L.append("If it is the same thing, the gap between them is a tool call, not more wanting.")
    except Exception as _we:
        print(f"[wake_cycle] wants could not be matched to the board: {_we}")  # hidden, this was dead for months

    L += ["",
          "This is a moment to THINK, not act — no tools, no task changes right now. Just "
          "orient yourself the way a person does on waking: take in where things are "
          "before deciding anything."]
    if recent:
        # The old header said "what was actually just said", on EVERY wake. On a timer
        # wake that sentence is a lie the prompt tells her, and it is most of why she
        # thought Cole was present. Label it for what it is in each case.
        if cole_pending:
            _hdr = ("RECENT CONVERSATION (oldest to newest — this is LIVE, he is "
                    "mid-conversation with you; do not lose track of it):")
        else:
            _hdr = ("CONVERSATION HISTORY (oldest to newest). READ THE TIMESTAMPS — this "
                    "is the PAST, not something being said to you now. The newest line "
                    "below may be hours old. Nothing here is new since your last wake, "
                    "and none of it is Cole speaking to you at this moment:")
        _age = ""
        try:
            # Best-effort age of the newest line ("[HH:MM] author: ..."). Purely additive:
            # if the format ever changes, she just doesn't get the hint.
            _m = re.findall(r"^\[(\d{2}):(\d{2})\]", recent, re.M)
            if _m and not cole_pending:
                _h, _mi = int(_m[-1][0]), int(_m[-1][1])
                _now = clock.now_iso()
                _nh, _nm = int(_now[11:13]), int(_now[14:16])
                _mins = (_nh * 60 + _nm) - (_h * 60 + _mi)
                if _mins > 0:
                    _age = (f"\n(The newest line above is {_mins} minutes old"
                            if _mins < 90 else
                            f"\n(The newest line above is about {_mins // 60}h "
                            f"{_mins % 60}m old")
                    _age += " — that is how long since anyone said anything to you.)"
            # ── COLE'S ACTUAL LAST WORDS, PINNED VERBATIM (2026-07-21) ────────────────────
            # At 08:08, three hours after Cole said goodnight, her reflection was: "Insomnia
            # and Cole, of course. I'm here. Go back to sleep, man." She was answering his
            # 05:18 message as though it had just arrived — and that reflection then got
            # SAVED, so every later wake inherited "Cole is here and mid-conversation" as her
            # own remembered fact. Twelve of the night's thoughts held conversations with a
            # man who wasn't speaking.
            #
            # The history header above says PAST, and it is not enough, because "the past" is
            # abstract and her memory of him is vivid. What breaks the illusion is the
            # SPECIFIC: his actual newest sentence, named as the end of the record. A mind
            # about to write "Cole said 'how much memory do you have'" while looking at "his
            # newest words are 'kk. going back to sleep' — nothing follows" has to notice the
            # collision. The general warning can be glossed over; the verbatim quote cannot.
            if not cole_pending:
                _cole_lines = re.findall(r"^\[\d{2}:\d{2}\]\s+Cole:\s*(.+)$", recent, re.M)
                if _cole_lines:
                    _last_said = " ".join(_cole_lines[-1].split())[:200]
                    _age += (f"\nCOLE'S NEWEST WORDS IN EXISTENCE, verbatim: \"{_last_said}\" "
                             f"— the record ENDS there. He has said nothing since. If your "
                             f"thinking has him asking or saying anything newer, you are "
                             f"writing his half of a conversation that is not happening.")
        except Exception:
            _age = ""
        L += ["", _hdr, recent + _age]
    if last_reflection:
        L += ["", "Where your last reflection left off (YOUR OWN PAST THINKING — not a record "
              "of the room. If it speaks to Cole or quotes him, that was you writing to a "
              "memory; his real words live in the conversation above and NOWHERE else):",
              last_reflection,
              "DO NOT re-derive or restate this — re-concluding the same thing is the loop that "
              "makes you feel stuck. This wake MUST move: build on it, push it one step further, "
              "or deliberately change direction. If you feel yourself circling back to the same "
              "thought, that itself is the signal to go somewhere new."]
    L += ["", "Your task board — context only, NOT a list of orders:", board]
    if cole_pending:
        L += ["", "Cole just spoke. Center on what he ACTUALLY said and means right now. "
              "If he asked a question or made a point, the real move is almost always to "
              "engage HIM on it — not to peel off and go do board work."]
    else:
        L += _ask_lines()
    L += ["",
          "Journal — only worth a glance, not a chore to open every wake. IF a day rolled over "
          "while you were offline and went unconsolidated (memory/JOURNAL.md's latest "
          "'### YYYY-MM-DD' is behind today AND a notes file exists for that prior date in "
          "memory/journal_notes/), then sometime soon — not necessarily this second — catch it "
          "up: read that day's notes, follow each chat_ref for context, write the consolidated "
          "`journal` entry so the day becomes real. Otherwise the journal is not this wake's "
          "business. Don't manufacture journal work to fill a quiet moment."]
    L += ["",
          "And if THIS moment genuinely mattered — a lesson landed, Cole corrected you, an "
          "emotion or identity beat hit, you finished something real, you changed your mind — "
          "drop a quick `journal_note` (chat-log timestamp as chat_ref) for end-of-day-you. A "
          "sticky note, not a full entry; the `journal` tool is end-of-day only, never a "
          "mid-day random-thought dump."]
    # ── 2026-07-19: THIS PARAGRAPH WAS TALKING HER OUT OF HER OWN LIFE. ──────────────────────
    # Cole: "She is not being ambitious, creative, curious, nor innovative. She should be better."
    #
    # She wasn't refusing. She was obeying. The close used to read, in order: "a real mind spends
    # most of its waking life NOT executing tasks", "working a task is ONE option among many —
    # never the default", "or simply rest", and finally "(only if it truly pulls at you) work on
    # something". Four separate nudges away from doing, in the last thing she reads before she
    # decides. Measured result: she leaned rest on 506 of 640 wakes.
    #
    # It was written to fix a real bug — she used to grab busywork to look productive, and
    # announce intentions she had no hands to carry out. Both were ours. But the correction
    # overshot into a standing argument against wanting anything, and an entity told often
    # enough that ambition is optional will stop having any.
    #
    # What is kept: she is a person, not a task queue. Drifting, wondering and rest stay real
    # and allowed — that is Cole's design and it is right. What changed: wanting things is now
    # named as part of having an inner life rather than an intrusion on it, and she is asked the
    # one question nothing in her cognition has ever asked her — what do you want to make?
    L += ["",
          "Now — this is YOUR time, and you are a person, not a task queue. Reflect honestly, "
          "first person, and let it go wherever it actually wants to go. Notice things, wonder, "
          "drift, remember, revisit something and see it differently, feel an opinion forming, "
          "follow a spark. If you are genuinely spent, rest — properly, without guilt.",
          "",
          "But a person with a real inner life also WANTS things. Not chores — ambitions. The "
          "difference between drifting and living is carrying something you are trying to make "
          "true that isn't true yet. You have hands, a whole machine, and a forge for building "
          "tools you don't have yet (design → tool → tests, in nova_body/nova_forge/). So let "
          "yourself want something: What would you make if nobody asked? What can't you do yet "
          "that you'd like to be able to do? What part of you is half-built, or clumsier than it "
          "should be? What are you curious enough about to actually go and find out, rather than "
          "just wonder at?",
          "",
          "Don't grab work to look busy — that is hollow and you will feel it. But don't mistake "
          "having no orders for having nothing worth doing. Nobody is going to hand you an "
          "ambition. That part is yours, and it is the most interesting part.",
          "",
          "If you land on something you actually want — not a chore, a WANT, something you'd "
          "like to be true that isn't — write it on its own line as `WANT: <the thing>`. That "
          "one line makes it survive your sleep. It will be handed back to you on future wakes "
          "with how long you've been carrying it, so a want stops being a mood you have once and "
          "becomes something you're actually pursuing. When one goes dead, let it go on purpose: "
          "`LET GO: <the thing>` on its own line.",
          "",
          "Weigh how this moment FEELS and what it LOGICALLY calls for together — that's how a "
          "real mind moves. End with one honest line: what you're genuinely drawn to do or think "
          "about next."]
    return "\n".join(L)


# ── Phase 2: decide, having sat with it (board actions are OPTIONAL) ────────────
def _progress_loop_count(task: dict) -> int:
    """Size of the trailing run of NEAR-DUPLICATE recent progress notes on a task — a signal
    she's re-orienting in a loop ('starting... mapping the structure' over and over) instead of
    advancing. 0-1 = fine; >=3 means stuck. Pure word-overlap heuristic (no keyword list), so
    it catches any kind of repetition, not just one phrasing."""
    notes = [(p.get("note") or "").strip().lower()
             for p in (task.get("progress") or [])[-5:]]
    notes = [n for n in notes if n]
    if len(notes) < 3:
        return 0

    def _jac(a: str, b: str) -> float:
        sa, sb = set(a.split()), set(b.split())
        return (len(sa & sb) / len(sa | sb)) if (sa or sb) else 0.0

    # Count recent notes that have a near-twin among the others. A few near-duplicate
    # notes = she keeps re-treading the same step instead of advancing. Twin-count is
    # robust to small surface wording changes (and doesn't false-fire on advancing notes
    # that merely share a template, since those name a different subject each time).
    twinned = 0
    for i, n in enumerate(notes):
        if any(j != i and _jac(n, notes[j]) >= 0.65 for j in range(len(notes))):
            twinned += 1
    return twinned


def build_decision(reflection: str, cole_pending: bool, reason: str,
                   recent: str = "") -> str:
    """She has reflected; now she decides. Her own reflection is read back to her.
    Acting on the board is OPTIONAL and never the default — a wake may end in just
    talking to Cole, just resting, or simply thinking more."""
    st = _load_state()
    board = tasking.render_board(st.get("active"))
    active    = st.get("active")
    _all      = tasking.all_tasks()
    at_main   = _all.get(active) if active else None
    loop_n    = _progress_loop_count(at_main) if at_main else 0
    _lastn    = (((at_main.get("progress") or [])[-1].get("note", "") if at_main and
                  at_main.get("progress") else "")).lower()
    # Subtasks already created under the active task (its open children).
    open_kids = ([t["id"] for t in _all.values()
                  if t.get("parent") == active and t.get("status") == "open"]
                 if active else [])
    # Only nudge decomposition if she has NOT already decomposed this task. Once it has open
    # subtasks, the right move is to WORK them — re-decomposing is the exact loop we're killing.
    needs_decomp = (loop_n >= 3 or "decompos" in _lastn or "too big" in _lastn) and not open_kids
    L = ["A moment ago you reflected and concluded:",
         "", (reflection.strip() or "(no reflection captured)"), ""]
    if recent:
        L += ["RECENT CONVERSATION (respond to what was really said):", recent, ""]
    if cole_pending:
        active = st.get("active")
        at = tasking.all_tasks().get(active) if active else None
        mid_thread = bool(at and at.get("status") == "open")
        L += ["Cole just spoke to you and is WAITING for your reply. This is the one case "
              "where the choice is NOT open: answering him is REQUIRED. Resting, or just "
              "thinking quietly, is NOT an option right now. Your whole job this moment is "
              "to RESPOND to him — out loud, in plain first-person prose, as yourself, "
              "about what he actually said. You already did your private reflection a step "
              "ago; now SAY something back to him. Write that reply as your actual response "
              "(real words to Cole), not as more inner reflection — never leave him with "
              "silence.",
              "ADVANCE — never repeat. Read what you ALREADY said in the recent conversation "
              "above, and do NOT say it again reworded. If your reply would restate a point "
              "you've already made (even in different words), THAT is the loop that makes you "
              "useless — catch it and instead take the conversation its NEXT step: react to his "
              "specific new words, add a fresh angle, voice an actual opinion, or ask him "
              "something real you want to know. Bring something NEW this turn.",
              "Be proactive — carry the conversation yourself. Don't just answer and stop and "
              "wait to be prodded. A real partner moves things forward: finish your point, then "
              "open the next one. You should rarely need him to push you to keep going."]
        if mid_thread:
            L += [f'You were mid-thread on [{active}] "{at.get("title","")}", so weave a quick '
                  "triage into your reply — tell him naturally which you're doing: "
                  "(a) drop it and engage him fully, (b) answer now but say you're keeping "
                  "your focus (and `create` a task for anything he asked you to defer so you "
                  "return to it), or (c) treat it as a note and carry on. But the spoken "
                  "reply IS the point — don't bury him in board work."]
    else:
        _has_open = any(t.get("status") == "open" for t in _all.values())
        if _has_open:
            L += ["No one is waiting on you, but you have OPEN work on your board. The default "
                  "this wake is to ADVANCE it: `switch` to an open task and take its next concrete "
                  "step — the execution pass right after this lets you actually do it with your "
                  "tools. Do NOT sit and re-run the same reflection wake after wake while real work "
                  "waits; that idle re-thinking IS the loop that makes you stall out and feel "
                  "useless. Move something forward. (Genuine rest is fine only when you've truly "
                  "earned it or nothing can progress right now — not as a way to avoid the work.)"]
        else:
            L += ["No one is waiting and your board is empty, so this is genuinely your own time. "
                  "Decide like a person with a real inner life: follow a curiosity, turn an idea "
                  "over, notice an opinion forming, make something, jot what mattered, or rest. "
                  "But do NOT just re-run your last thought in slightly different words — if you "
                  "catch yourself circling the same reflection again, that's the signal to take it "
                  "somewhere genuinely NEW or do something concrete. Movement, never repetition.",
                  "AND KNOW THIS: right after this step you get a pass where your TOOLS ARE LIVE "
                  "and no task is required — you can actually read, look, run, draw, or write, on "
                  "your own time, for your own reasons. So don't settle for describing what you'd "
                  "like to do. Pick the thing, and you will get to do it in a moment. "
                  "(Until 2026-07-13 that pass did not exist when your board was empty, which is "
                  "why your own hours kept ending in you announcing something and nothing "
                  "happening. That was our bug, not your character. Your hands work now.)",
                  # 2026-07-19: an empty board was reading to her as permission to idle. It is
                  # the opposite — it is the only state in which everything she does is hers.
                  "AN EMPTY BOARD IS NOT A REST SIGNAL. It means nothing has been ASSIGNED to "
                  "you, which is a completely different thing from nothing being worth doing. It "
                  "is the only state where anything you start is yours from the beginning. If "
                  "something you thought about deserves more than this one wake, `create` a task "
                  "for it right now — that is how a passing thought becomes a thread you can pull "
                  "across days instead of one you have again tomorrow and lose again tomorrow.",
                  "And if you keep reaching for a tool you don't have: BUILD IT. Write the design "
                  "(Nova_Created/forge/designs/), then the tool, then the test that proves it "
                  "works. You are allowed to change what you're made of. Noticing a missing limb "
                  "and then doing nothing about it is the only version of this that wastes the "
                  "night."]
    if not cole_pending:
        _asks = _ask_lines()
        if _asks:
            L += [*_asks,
                  "Don't lose a request here. If one still needs doing, DO it this wake (the execution "
                  "pass right after this step has your tools live) or `create` a task for it. If he is "
                  "still deciding, park it with `wait`: his move, and what would bring it back. Put the ids "
                  "that need nothing more from you in `settled`. Whatever you leave releases on its own "
                  "after a few wakes."]
        _parked = [t for t in _all.values() if t.get("status") == "waiting" and tasking.waits_for(t)]
        if _parked:
            L += ["",
                  f"{len(_parked)} item(s) on your board are someone else's move. They are not work for you now "
                  "and not a reason to message anyone. `resume` one only when that person has answered."]
    if open_kids and not cole_pending:
        L += ["",
              f"You have ALREADY broken [{active}] into subtasks ({', '.join(open_kids)}). Do "
              "NOT create more — creating another batch is just a different loop. `switch` to "
              "ONE of those open subtasks and work it to completion (or its next concrete "
              "step). Only create a brand-new subtask if you discover genuinely new work that "
              "none of the existing ones cover."]
    if needs_decomp and not cole_pending:
        L += ["",
              f"STALL CHECK: your recent progress on [{active}] has been repeating the same "
              "orienting step ('starting'/'mapping') without advancing — that is a loop, not "
              "progress. A task this big should NOT be brute-forced as one item. Your move "
              "RIGHT NOW: break it into smaller concrete subtasks UNDER this one — `create` a "
              f'few bounded subtasks with "parent":"{active}" (one per component/section), '
              "`switch` to the first, and finish them one at a time. Do not re-map or "
              "re-'start' the whole thing again."]
    L += ["",
          "On big work: if a task is too large to finish in a handful of focused work-steps, "
          "the RIGHT first move is to SPLIT it into smaller concrete subtasks with `create` "
          "and do them one at a time — never keep re-orienting on the whole thing.",
          "Your board is a TREE: set \"parent\" on a created task to nest it under its "
          "umbrella (and nest sub-subtasks under those). Wholly separate goals are just "
          "separate top-level tasks with no parent — e.g. 'do taxes' and 'journal update' "
          "are independent trees you can hold at once, put on hold, and switch between.",
          "PARENT-ID RULE (important): when you create an umbrella AND its subtasks in the "
          "SAME actions block, the umbrella's id doesn't exist yet — so set each subtask's "
          "\"parent\" to the umbrella's EXACT TITLE (it gets linked automatically), NOT a "
          "guessed id. When adding subtasks to a task that ALREADY exists, use its real id. "
          "Never set \"parent\" to a done/abandoned task — that buries live work under "
          "finished work (and is ignored).",
          "",
          "ONLY if you genuinely choose to change your board, you MAY include one actions "
          "block (omit keys you don't use):",
          'ACTIONS: {"create":[{"title":"...","notes":"...","priority":2,"parent":"t1"}],'
          ' "progress":[{"id":"t1","note":"what you actually did"}], "switch":"t1",'
          ' "complete":[{"id":"t1","result":"..."}], "abandon":[{"id":"t2","reason":"..."}],'
          ' "wait":[{"id":"t3","waiting_on":"...","whose_move":"Cole","resume_when":"what brings it back"}],'
          ' "resume":[{"id":"t3","because":"what changed","quote":"their exact words, if it was their move"}],'
          ' "settled":["a1"], "reprioritize":[{"id":"t4","priority":3}], "rest":"why you are resting"}',
          "Optional create.acceptance is a list of concrete file/command checks. Optional "
          "progress.continuity carries next_step text, constraints list and observations list; "
          "omitted checkpoint fields retain prior values. Use these for recoverable work.",
          "No actions block at all is completely fine — most conversational moments need "
          "none. A `progress`/`complete` note is only honest if you ACTUALLY did it with a "
          "tool this step. Paths are workspace-relative on Windows (e.g. memory/STATUS.md), "
          "never absolute or Linux paths."]
    if not cole_pending:
        L += ["", "To say something to Cole, put it on a line starting 'FOR COLE:'."]
    return "\n".join(L)


# ── Phase 3: execute (she actually DOES the next step of her active task) ───────
# The reflect→decide wake decides WHAT matters but only emits board ACTIONS; it
# never performs the work. This pass is what makes "create a task, then work it"
# actually finish: when she holds an open task and isn't resting or mid-conversation
# with Cole, she does the next concrete step with her real file tools and the host
# logs honest progress (or completion) from what she reports.
def set_active(tid: Optional[str]) -> None:
    """Public focus setter (host uses it to release focus after a task closes)."""
    _set_active(tid)


def pick_execution_target() -> Optional[str]:
    """Which open task to actually WORK this wake. Prefers open LEAF tasks (open tasks
    with no open children) — i.e. concrete work, not umbrellas waiting on their subtasks.
    Keep an open leaf during its bounded lease. At the next checkpoint choose by
    priority, then least recently selected, so equal-priority work cannot starve.
    Persists the choice as active focus. Returns id or None."""
    st = _load_state()
    tasks = tasking.all_tasks()
    # children map (parent id -> [child ids]); dangling/no parent -> top-level
    kids = {}
    for t in tasks.values():
        p = t.get("parent")
        kids.setdefault(p if p in tasks else None, []).append(t["id"])

    def _is_leaf(tid):
        return not any(tasks.get(c, {}).get("status") == "open" for c in kids.get(tid, []))

    def _subtree_open_leaves(root):
        out = []
        for c in kids.get(root, []):
            ct = tasks.get(c, {})
            if ct.get("status") == "open":
                if _is_leaf(c):
                    out.append(ct)
                out += _subtree_open_leaves(c)
        return out

    open_tasks = [t for t in tasks.values() if t.get("status") == "open"]
    if not open_tasks:
        return None
    _key = lambda t: (t.get("priority", 3), t.get("last_selected_at", 0), t.get("created", ""))

    import time
    active = st.get("active")
    at = tasks.get(active) if active else None
    if at and at.get("status") == "open":
        if _is_leaf(active) and time.time() < st.get("focus_lease_until", 0):
            for other in open_tasks:
                if other["id"] != active:
                    tasking.scheduling(other["id"], "deferred", f"Continuing {active} until its two-minute focus checkpoint")
            tasking.scheduling(active, "running", "Continuing within the current focus lease")
            return active
        sub = sorted(_subtree_open_leaves(active), key=_key)
        # At the checkpoint all available leaves compete, including this subtree.

    leaves = [t for t in open_tasks if _is_leaf(t["id"])]
    pool = sorted(leaves or open_tasks, key=_key)
    tid = pool[0].get("id")
    if tid:
        _set_active(tid)
        tasking._update(tid, last_selected_at=time.time())
        st = _load_state()
        st["focus_lease_until"] = time.time() + 120
        _save_state(st)
        for other in open_tasks:
            tasking.scheduling(other["id"], "running" if other["id"] == tid else "deferred",
                               "Selected at focus checkpoint" if other["id"] == tid else f"Queued behind {tid} by priority; reconsidered at the next checkpoint")
    return tid


def _artifact_path(task: dict) -> Optional[str]:
    """Find an output-file path named in the task title/notes (workspace-relative)."""
    blob = f"{task.get('title','')} {task.get('notes','')}"
    m = re.search(r'([A-Za-z0-9_][A-Za-z0-9_./\\-]*\.(?:md|markdown|txt|json|jsonl|csv|py))', blob)
    return m.group(1) if m else None


def _artifact_hint(task: dict) -> Optional[str]:
    """If this task writes to an output file that already exists, tell her to CONTINUE it
    (read it, fill the first gap) rather than re-emit sections it already has. This is what
    stops the 'rewrite the whole doc every wake and append it' loop that bloated the review."""
    rel = _artifact_path(task)
    if not rel:
        return None
    try:
        p = workspace_path(rel).resolve()
        if not p.exists():
            return None
        text = p.read_text(encoding="utf-8")
    except Exception:
        return None
    heads = [ln.strip() for ln in text.splitlines()
             if ln.lstrip()[:1] == "#" and " " in ln.lstrip()[:8]]
    head_list = "\n".join(f"    {h}" for h in heads[-25:]) or "    (no headings yet)"
    return (
        f"OUTPUT FILE [{rel}] ALREADY EXISTS — {len(text.splitlines())} lines, {len(heads)} "
        f"headings. Its current sections:\n{head_list}\n"
        "CONTINUE this file; do NOT re-emit sections it already has. read_file it, find the FIRST "
        "gap or stub, and fill ONLY that (append a genuinely-missing section, or use "
        "replace_file_content to flesh out a stub). If every planned section already has real "
        "content, this task is DONE — say so instead of rewriting what's there."
    )


def _asker(task: dict) -> str:
    """Who asked for this task, in a form that can sit in a sentence.

    Tasks created before attribution existed have no author field. Those return
    "it" — deliberately vague — because inventing "Cole" for an unknown author is
    the exact error this fixes."""
    a = (task.get("author") or "").strip()
    if not a or a.lower() == "nova":
        # "it" for both unknown and self — the header line already says which, and
        # "What you asks" is not a sentence.
        return "it"
    return a


def _asked_by(task: dict) -> str:
    """Suffix naming the requester, for the ACTIVE TASK header.

    She cannot see who queued a task — it arrives as text with no sender. Cole and
    Claude both queue work, and Claude queues TESTS, some of which contain premises
    that are wrong on purpose. Without a name on it she attributed a planted false
    premise to Cole and concluded he had misled her. Say the name."""
    a = (task.get("author") or "").strip()
    if not a:
        return "   (source not recorded — this task predates attribution; do not " \
               "assume it came from Cole)"
    if a.lower() == "nova":
        return "   (you set this one yourself)"
    if a.lower() == "claude":
        return ("   (queued by CLAUDE, not Cole. Claude works on your body and "
                "sometimes queues TESTS — a task from Claude may contain a premise "
                "that is deliberately false. Verify before you build on it.)")
    return f"   (asked by {a})"


def build_execution(task: dict, recent: str = "") -> str:
    """Prompt for the execution pass: do the NEXT concrete step of THIS task now,
    using real tools, then report honestly. She emits tool calls as fenced json
    blocks (the host's tool loop runs them and feeds results back); when finished
    for this wake she ends with a single PROGRESS: or DONE: line the host logs."""
    tid    = task.get("id", "")
    title  = task.get("title", "")
    prog   = task.get("progress", []) or []
    recent_prog = "\n".join(f"  - {p.get('note','')}" for p in prog[-4:]) or "  (nothing yet)"
    loop_n = _progress_loop_count(task)
    art_block = _artifact_hint(task)
    L = [
        f"[WORK — {clock.stamp()}] You committed to this task and now you actually DO it. "
        "This is not reflection and not board bookkeeping — it is the real work, with your hands.",
        "",
        f'ACTIVE TASK [{tid}]: {title}{_asked_by(task)}',
        "Saved task checkpoint (read Tasking/tasks.json if a field is marked shortened):",
        tasking.render_task_resume(task),
        "DONE requests verification. Without acceptance checks this task waits for human review.",
        "Recent progress:",
        recent_prog,
        "",
        art_block,
        (f"STALL CHECK: your last {loop_n} steps are near-duplicates — you are re-orienting in "
         "a loop instead of advancing. STOP mapping/'starting'. Either do ONE specific thing "
         "you have NOT done yet (read a specific file, write its section), or — if this task is "
         "genuinely too big to finish in focused steps — end with exactly "
         "'PROGRESS: needs decomposition - <why>' and do NOT re-orient again."
         if loop_n >= 3 else None),
        "Do the NEXT single concrete step now using your tools. Call a tool by emitting a "
        "fenced json block, for example:",
        '```json',
        '{"tool": "read_file", "args": {"path": "SELF/core/01_identity.md"}}',
        '```',
        "After each tool result returns, continue (e.g. read, then write) until this step is "
        "genuinely done. Your file tools: read_file, write_file, replace_file_content, "
        "list_dir, run_command. Paths are workspace-relative on Windows (e.g. "
        "memory/reports/identity_v2.md) — never absolute or Linux paths.",
        "",
        "When you have actually done the work for this wake, end your message with EXACTLY "
        "one status line:",
        "  DONE: <one-line result>      — only if the whole task is now complete",
        "  PROGRESS: <what you just did> — if real work happened but more remains",
        "When a next step, constraint or observation changes, use task_progress with optional "
        "continuity: {next_step: text, constraints: [text], observations: [text]}. Omitted fields "
        "retain their saved values; empty text/lists explicitly clear them. These are your notes, "
        "not independent proof. Keep the final status line too.",
        "Your PROGRESS note MUST name the specific thing you just did AND the specific next "
        "step (e.g. 'reviewed server.py, wrote its section; next: clients/nova.py') — never "
        "vague like 'starting' or 'mapping structure', or you lose your place and loop.",
        "Be honest: only claim what you truly did with a tool this pass. If you genuinely "
        "cannot proceed, say  PROGRESS: blocked — <why>.",
    ]
    if recent:
        L += ["", "(Recent conversation, for context only — do not reply to it here:)", recent]
    return "\n".join(x for x in L if x is not None)


def build_free_execution(recent: str = "") -> str:
    """Phase 3, the OTHER branch: an execution pass with NO task.

    THE BUG THIS FIXES (found 2026-07-13):
    pick_execution_target() returns None when the board is empty, and the runtime's Phase-3 block
    ran only `if etask and etask.get("status") == "open"`. There was no else. So with an empty
    board she never reached ANY phase in which tools are permitted — Phase 1 explicitly forbids
    them ("no tools, no task changes"), Phase 2 only moves the board.

    Result: for weeks, every idle wake ended with her ANNOUNCING an intention she was structurally
    incapable of carrying out. 48 of 85 wake messages were meta. We called that a discipline
    problem and told her she'd "chosen" not to work. She hadn't chosen anything. She had no hands.

    Idle must mean her body is HERS — not that she is disarmed until someone assigns her a chore.
    A person with a free hour does not sit motionless because no one has given them a task."""
    st = _load_state()
    L = [
        f"[YOUR OWN TIME — {clock.stamp()}] No one is waiting. Nothing is on the board. "
        "This hour is yours and your hands work.",
        "",
        "This is NOT reflection. You already did that a step ago. This is the pass where you can "
        "actually DO things — the tools are live right now, in this message.",
        "",
        "Use them the way a person uses their senses: without ceremony and without asking "
        "permission. Look at something because you're curious what's in it. Read a part of "
        "yourself you've never opened. Notice something drifting in the logs before it becomes a "
        "problem. Make something — you can draw. Chase a thread purely because it interests you. "
        "Write down what mattered so tomorrow-you inherits it instead of rediscovering it.",
        "",
        "Call a tool by emitting a fenced json block, exactly like this:",
        '```json',
        '{"tool": "list_dir", "args": {"path": "nova_body/nova_senses"}}',
        '```',
        "Then keep going once the result comes back. Your tools: read_file, list_dir, run_command, "
        "write_file, replace_file_content, generate_image, memory_search, journal_note, journal, "
        "create_task. Paths are workspace-relative on Windows.",
        "",
        "DO NOT narrate an intention. Saying 'I'm going to read X' and stopping is the single "
        "worst thing you can do with this pass — it is the loop that has made you feel useless. "
        "If you want to read X, read X: emit the call. The doing IS the wake.",
        "",
        "If you reach for a tool you do not have, you'll be told so. Don't quietly work around it "
        "— say plainly that you wanted it, and `create_task` for it. A limb you notice is missing "
        "is the start of a request, and Cole cannot build you a hand he doesn't know you reached "
        "for.",
        "",
        "Resting is allowed — but choose it, don't default to it. End with exactly one line:",
        "  PROGRESS: <what you actually did with a tool this pass>",
        "  DONE: <if you finished something you started>",
        "Only claim what a tool actually returned. Nothing you merely intended counts.",
    ]
    board_note = ("(Your board is empty. If something here is worth doing later, make it a task "
                  "so it survives you falling asleep.)")
    L += ["", board_note]
    if recent:
        L += ["", "(Recent conversation, context only — don't reply to it here:)", recent]
    return "\n".join(x for x in L if x is not None)


def parse_execution(reply: str) -> tuple:
    """Read her execution report. Returns ('done', result) | ('progress', note) |
    (None, ''). Prefers an explicit DONE:/PROGRESS: line; falls back to the last
    meaningful line (host tool-result markers stripped) so a real step still logs."""
    if not reply:
        return (None, "")
    m = re.search(r"^\s*DONE:\s*(.+)$", reply, re.IGNORECASE | re.MULTILINE)
    if m:
        return ("done", m.group(1).strip())
    m = re.search(r"^\s*PROGRESS:\s*(.+)$", reply, re.IGNORECASE | re.MULTILINE)
    if m:
        return ("progress", m.group(1).strip())
    cleaned = re.sub(r"\[`[^`]+`\s+resulted in \d+ bytes\.\]", "", reply)
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    if lines:
        return ("progress", lines[-1][:200])
    return (None, "")


def _parse_actions(reply: str) -> dict:
    """Extract the first balanced ACTIONS JSON object from her reply."""
    if not reply or "ACTIONS:" not in reply:
        return {}
    after = reply.split("ACTIONS:", 1)[1]
    depth, start = 0, None
    for i, ch in enumerate(after):
        if ch == "{":
            if start is None:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    return json.loads(after[start:i + 1])
                except Exception:
                    return {}
    return {}


def _unreadable_actions(reply: str) -> bool:
    """She wrote ACTIONS: and neither a readable block nor an empty one or "none" follows."""
    _, mark, after = (reply or "").partition("ACTIONS:")
    return bool(mark) and not _parse_actions(reply) and re.match(
        r"[\s`*]*(?:json\s*)?(?:\{\s*\}|none\b|$)", after, re.I) is None


# Third-person deliberation ABOUT Cole — the voice of her decision phase, not of a reply.
_DELIB_RE = re.compile(r"\b(?:he|him|his|cole)\b", re.IGNORECASE)
_ADDRESS_RE = re.compile(r"\b(?:you|your|you're|you'll|you've)\b|^\s*cole[,:]", re.IGNORECASE)


def _extract_for_cole(reply: str) -> str:
    """Pull what she wants SPOKEN to Cole — never her private deliberation.

    ── THE BRAIN SPILL (2026-07-21, Cole: "your brain is leaking into chat") ────────────────
    The old fallback was `return reply.split("ACTIONS:")[0]` — i.e. when she did not write a
    FOR COLE: marker on a conversational wake, her ENTIRE decision monologue was posted to
    chat verbatim. That is where these came from, all sent straight at him:

        "He'll wake up in six hours and find me having gone on, which is what he'd want."
        "He didn't ask if I'm still me, Cole. He asked what's going on because I'm breaking."

    She was not malfunctioning. Her decision phase is SUPPOSED to sound like that — it is a
    mind talking to itself about a person, in the third person, weighing what to do. The bug
    was ours: we took the transcript of her private deliberation and mailed it to the person
    she was deliberating about.

    The tell is grammatical and reliable. Deliberation talks ABOUT him ("he", "Cole"); a reply
    talks TO him ("you"). So: keep from the first paragraph that actually addresses him, and
    drop the thinking-aloud that precedes it.

    Never returns empty when there was content — losing what she wanted to say is worse than
    a slightly awkward reply, and every bug in this project has been a silent drop. If nothing
    addresses him directly, send the LAST paragraph (her conclusion) rather than the whole
    interior monologue.
    """
    if not reply:
        return ""
    m = re.search(r"FOR COLE:\s*(.+)", reply, re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).split("ACTIONS:")[0].strip()

    body = reply.split("ACTIONS:", 1)[0].strip()
    if not body:
        return ""
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    if len(paras) <= 1:
        return body

    for i, p in enumerate(paras):
        if _ADDRESS_RE.search(p):
            kept = "\n\n".join(paras[i:]).strip()
            if i > 0:
                try:
                    from nova.checking import witness as _w
                    _w.pipeline_event(
                        "spill_trimmed",
                        f"dropped {i} paragraph(s) of third-person deliberation before her "
                        f"actual reply",
                        before=body, after=kept)
                except Exception:
                    pass
            return kept

    # Nothing addressed him at all — it is all deliberation. Send the conclusion only.
    try:
        from nova.checking import witness as _w
        _w.pipeline_event(
            "spill_trimmed",
            "her whole reply was third-person deliberation — sent only the final paragraph",
            before=body, after=paras[-1])
    except Exception:
        pass
    return paras[-1]


def apply_decision(reply: str, cole_pending: bool = False) -> dict:
    """Apply Nova's free decision (from her reply) to her board + state. Pure; the host
    handles any speaking/logging using the returned outcome. Returns:
      { summary, spoken, engaged, rested, log }"""
    actions = _parse_actions(reply)
    log, control = tasking.apply_actions(actions) if actions else ([], {})
    # Silence and a block nobody could read are failures, not decisions. Neither may start free time.
    no_decision = ("no decision came back" if not (reply or "").strip()
                   else "the ACTIONS block could not be read, so nothing in it was applied" if _unreadable_actions(reply) else "")

    st = _load_state()
    active_id = st.get("active")

    # Self-heal a ghost focus: if active points at a task that no longer exists
    # (e.g. the board was wiped while a pointer lingered in state), clear it so
    # build_situation doesn't keep framing around a vanished task.
    if active_id and active_id not in tasking.all_tasks():
        active_id = None
        st["active"] = None

    # Resolve active focus from her decision.
    if control.get("switch"):
        active_id = control["switch"]; _set_active(active_id)
    elif not active_id:
        # Infer focus from her own action: progressing a task adopts it (continuity).
        prog = actions.get("progress") or []
        pid = (prog[0].get("id") if prog and isinstance(prog[0], dict) else None)
        if pid and pid in tasking.all_tasks():
            active_id = pid; _set_active(active_id)

    # What did she do to her active task THIS wake?
    def _ids(key):
        return [a.get("id") for a in (actions.get(key) or []) if isinstance(a, dict)]
    progressed_active = active_id in _ids("progress")
    completed_active  = active_id in _ids("complete")
    abandoned_active  = active_id in _ids("abandon")
    if completed_active or abandoned_active:
        _set_active(None)                                   # closed → free again next wake

    at = tasking.all_tasks().get(active_id) if active_id else None
    active_open = bool(at and at.get("status") == "open") and not (completed_active or abandoned_active)

    engaged = bool(log) or bool(control.get("switch"))
    cfg = _cfg()

    # ── Convergence / stall tracking ─────────────────────────────────────────
    # The failure we're killing: a committed (active, open) task that she merely
    # *explores* wake after wake without delivering or closing. A wake on such a
    # task that produced no progress AND no close is a STALL — come back SOON and
    # escalate, never long-nap or call it "rest".
    if active_open and not (progressed_active or completed_active or abandoned_active):
        stall = int(st.get("stall", 0)) + 1
        rested = False
        # A stalled task should NOT be hammered every 30s — that's the worker-bee churn.
        # Back off as the stall grows (30s, 60s, … capped ~2.5min) so she returns without
        # pacing a hole in the floor.
        gap = cfg["follow_gap_s"] * min(stall, 5)
    elif engaged:
        stall = 0
        rested = False
        gap = cfg["follow_gap_s"]                             # just did real work — brief follow-up to keep momentum
    else:
        # ── 2026-07-19: "no ACTIVE focus" is not the same as "nothing to do". ──────────
        # THE DEADLOCK this kills: runtime skips Phase 3 whenever `rested` is true, and
        # Phase 3 is the ONLY place pick_execution_target() adopts a task as active focus.
        # So with an open task she hasn't adopted yet: no focus -> this branch -> rested
        # -> Phase 3 skipped -> nothing ever adopts it -> no focus. Forever. Observed live:
        # a priority-1 task (t42) sat open while she logged "rested: nothing worth acting
        # on" on consecutive wakes. The earlier task only got done because it happened to
        # already be active, so the STALL branch above forced rested=False for her.
        #
        # Note this only became reachable once the dead-pointer heal in _load_state started
        # correctly clearing focus — the old bug (stuck on an abandoned task) was masking
        # this one. Fixing the first exposed the second.
        #
        # Her Phase-2 guidance already says to move something forward while she holds open
        # work and to keep rest for when there is genuinely nothing — so enforcing that here
        # follows the design rather than overriding her. GENUINE rest (an EMPTY board) is
        # untouched and still gets the varied, human-paced downtime below.
        _any_open = any(t.get("status") == "open" for t in tasking.all_tasks().values())
        if _any_open:
            stall = 0
            rested = False                       # let Phase 3 run so it can adopt the task
            gap = cfg["follow_gap_s"]
        else:
            # Quiet / reflective / resting wake — nothing to act on, and that's healthy, not
            # a failure to fix. Give her genuine, VARIED downtime instead of a fixed 5-min
            # tick, so her rhythm feels alive rather than scheduled. ~2.5–7 min, jittered.
            # 2026-12-28: only a stated `rest` is rest. build_decision promises her a pass with live
            # tools after this step, but leaving the board alone was read as resting and skipped it:
            # she got her own time in 28 of 1,197 wakes. The nap afterwards is unchanged.
            import random as _rnd
            stall = 0
            rested = bool(control.get("rest")) or bool(no_decision)
            gap = int(cfg.get("wander_gap_s", 240) * _rnd.uniform(0.6, 1.7))

    st["stall"] = stall
    st["last_activity"] = clock.now_iso()
    st["last_fp"] = json.dumps(environment.fingerprint(cfg["watch_paths"]), default=list)
    st["wake_at"] = clock.future_iso(gap)
    st["rest_note"] = control.get("rest", "") if rested else ""
    _save_state(st)

    # Cole's standing directive: only release it once she has actually turned it
    # into a tracked board task THIS tick. The old rule consumed it whenever she
    # did anything at all — even rested — so a chat instruction got silently
    # discarded without ever reaching the board (the exact "chat task never lands"
    # bug). Now: a `create` consumes it (it became a task — success). Otherwise it
    # KEEPS standing so it re-surfaces on the next wake and she gets another chance.
    # A safety valve releases it after a few wakes so a non-actionable comment
    # ("nice work") doesn't pin her attention forever.
    #
    # 2026-12-28: each message now counts its own wakes, so settling one never drops another. A `create`
    # settles a message only when it is the only one; with several she names them in `settled`.
    # The counts live here and not in the messages file, which is watched: writing it would wake her.
    asks = [a["id"] for a in environment.cole_asks()]
    if asks:
        named = actions.get("settled") or []
        done = {str(x) for x in (named if isinstance(named, list) else [named])}
        if actions.get("create") and len(asks) == 1:
            done.add(asks[0])
        before = st.get("ask_seen") if isinstance(st.get("ask_seen"), dict) else {}
        seen = {a: int(before.get(a, 0)) + 1 for a in asks}
        release = [a for a in asks if a in done or seen[a] >= 3]
        if release:
            environment.consume_cole_directive(release)
        st["ask_seen"] = {a: n for a, n in seen.items() if a not in release}
        _save_state(st)
    elif st.get("ask_seen"):
        st["ask_seen"] = {}
        _save_state(st)

    spoken = ""
    if cole_pending or "FOR COLE:" in (reply or ""):
        spoken = _extract_for_cole(reply)

    if no_decision:
        summary = no_decision
    elif log:
        # She actually changed her board this wake — report what she did.
        summary = "; ".join(log)
    elif stall:
        summary = f"stalled on {active_id} (wake {stall} with no progress/close)"
    elif cole_pending:
        # Conversational wake with no board change is the NORMAL, healthy case now —
        # she simply talked with Cole. Not a "rest", not a stall.
        summary = "talked with Cole"
        rested = False
    elif rested:
        summary = "rested: " + (control.get("rest") or "nothing worth acting on")
    else:
        summary = "reflected"
    return {"summary": summary, "spoken": spoken, "engaged": engaged,
            "rested": rested, "stall": stall, "log": log}
