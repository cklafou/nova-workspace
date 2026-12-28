# @nova: Persist Nova’s canonical task board, acceptance criteria and optional resumable checkpoints.
# Last updated: 2026-12-28 20:44:06
# Executive task board — my prefrontal work board. Every task I choose to track,
#        by stable id (t1, t2…), with status/progress/result. My free-agency substrate:
#        create, switch, wait, abandon, complete, reprioritize — no enforced order.
#        Source of truth: nova_body/Tasking/tasks.json. Executive function, not memory.
"""
nova/thinking/task_board.py — Nova's executive task board
====================================================
Id-keyed single source of truth (Tasking/tasks.json). A task is identified by a stable
id assigned at creation; the title is a free label Nova may reword at will without
breaking identity (this kills the title-drift / key-mismatch bug class). No enforced
ordering — priority is HER weighting. Completed and abandoned tasks are KEPT
(remembered) so she never recreates or redoes them.

Pure file + logic — no chat/server dependency, so it survives the pluck-test and can
be used by any host.
"""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))
from nova_paths import BODY_ROOT as _NOVA_BODY_ROOT, WORKSPACE_ROOT as _NOVA_WORKSPACE_ROOT

from nova_paths import body_path

import os
import re
import json
import threading
from functools import wraps
from datetime import datetime
from pathlib import Path

WORKSPACE_ROOT = (Path(os.environ["NOVA_WORKSPACE"]) if "NOVA_WORKSPACE" in os.environ
                  else _NOVA_WORKSPACE_ROOT)
_STORE = body_path('Tasking') / "tasks.json"

OPEN, WAITING, DONE, ABANDONED = "open", "waiting", "done", "abandoned"
_lock = threading.RLock()


def _locked(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        with _lock:
            return fn(*args, **kwargs)
    return wrapped


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _load() -> dict:
    try:
        if _STORE.exists():
            d = json.loads(_STORE.read_text(encoding="utf-8"))
            d.setdefault("seq", 0)
            d.setdefault("tasks", {})
            return d
    except Exception as e:
        raise RuntimeError(f"Task board could not be read; refusing to replace it: {e}") from e
    return {"seq": 0, "tasks": {}}


def _save(store: dict) -> None:
    try:
        _STORE.parent.mkdir(parents=True, exist_ok=True)
        tmp = _STORE.with_suffix(".tmp")
        tmp.write_text(json.dumps(store, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, _STORE)
    except Exception as e:
        raise RuntimeError(f"Task board was not saved: {e}") from e


def all_tasks() -> dict:
    return _load()["tasks"]


def get(tid: str):
    return _load()["tasks"].get(tid)


@_locked
def _update(tid: str, **fields) -> bool:
    store = _load()
    t = store["tasks"].get(tid)
    if not t:
        return False
    for k, v in fields.items():
        if v is not None:
            t[k] = v
    t["updated"] = _now()
    _save(store)
    return True


@_locked
def create(title: str, notes: str = "", priority: int = 3, parent: str = None,
           author: str = "Nova", acceptance=None, *, whose_move: str = "", waiting_on: str = "",
           resume_when: str = "") -> str:
    """Create a task. `author` is WHO ASKED — and it matters more than it looks.

    2026-07-19: tasks carried no attribution, so every instruction reaching her read
    as Cole's. Claude queues tasks too, including tests. She was handed a deliberately
    false premise by Claude, reasoned about it well, and wrote "Cole was half-right"
    in her own notes — she believed Cole had lied to her. Cole's instruction on
    reading that: "I need her to be aware."

    With whose_move, waiting_on or resume_when it starts set aside: an open question is not work yet.

    Defaults to "Nova" because the common caller is her own apply_decision creating
    her own work. Hosts that queue on someone else's behalf pass the real name."""
    from nova.checking.verification import validate_checks
    checks = validate_checks(acceptance or [])
    if whose_move or waiting_on or resume_when:
        same = _already_aside(title, whose_move)
        if same:
            return same
    store = _load()
    store["seq"] += 1
    tid = f"t{store['seq']}"
    try:
        pr = int(priority)
    except Exception:
        pr = 3
    # Keep a parent pointer only if it refers to a real, still-OPEN task — never nest a
    # subtask under a done/abandoned task (that buries live work under finished work, the
    # exact mis-parent bug we hit when she used an old done id as a stand-in).
    par = None
    if parent and parent in store["tasks"]:
        if store["tasks"][parent].get("status") not in (DONE, ABANDONED):
            par = parent
    store["tasks"][tid] = {
        "id": tid, "title": (title or "").strip() or f"(untitled {tid})",
        "notes": notes or "", "priority": pr, "status": OPEN, "parent": par,
        "progress": [], "created": _now(), "updated": _now(),
        "author": (author or "").strip() or "Nova",
        "acceptance": checks,
        "scheduling": {"state": "queued", "reason": "Awaiting the next scheduling decision", "at": _now()},
    }
    _save(store)
    if whose_move or waiting_on or resume_when:
        wait(tid, waiting_on or resume_when or f"{whose_move}'s answer", whose_move=whose_move, resume_when=resume_when)
    return tid


def _already_aside(title, whose_move):
    """The id of the same open question if it is set aside already. She parked one twice within a minute.

    Only the same full title and the same person's move, apart from capitals and spaces. A second copy does
    no harm; swallowing "Do not paint the shed" because of "Paint the shed" would. The first one stays as it
    is: its marker decides what counts as an answer, and moving it would throw away one that has already come."""
    from nova.thinking.principals import person
    same = lambda text: " ".join(str(text or "").split()).casefold()
    whose = lambda name: person(name) or same(name)
    for task in _load()["tasks"].values():
        if task.get("status") == WAITING and same(task.get("title")) == same(title) and whose(task.get("whose_move")) == whose(whose_move):
            return task["id"]
    return None


def _continuity_patch(value):
    """Validate only supplied checkpoint fields; omitted fields retain prior values."""
    if value is None:
        return {}
    if not isinstance(value, dict) or set(value) - {"next_step", "constraints", "observations"}:
        raise ValueError("continuity must contain only next_step, constraints and observations")
    result = {}
    for key, item in value.items():
        if key == "next_step":
            if not isinstance(item, str) or len(item) > 1000:
                raise ValueError("continuity.next_step must be text of at most 1000 characters")
            result[key] = item
        else:
            limit = 400 if key == "constraints" else 600
            if (not isinstance(item, list) or len(item) > 8 or
                    any(not isinstance(entry, str) or len(entry) > limit for entry in item)):
                raise ValueError(f"continuity.{key} must contain up to 8 strings of at most {limit} characters")
            result[key] = list(item)
    return result


@_locked
def progress(tid: str, note: str, *, continuity=None) -> bool:
    store = _load()
    t = store["tasks"].get(tid)
    if not t:
        return False
    patch = _continuity_patch(continuity)
    if patch:
        previous = t.get("continuity", {})
        if not isinstance(previous, dict):
            raise ValueError("Saved continuity is malformed; refusing to overwrite it")
        t["continuity"] = {**previous, **patch, "updated": _now()}
    if note:
        t.setdefault("progress", []).append({"ts": _now(), "note": note})
        t["progress"] = t["progress"][-20:]
    t["updated"] = _now()
    _save(store)
    return True


def complete(tid: str, result: str = "", *, manual: bool = False) -> bool:
    return complete_with_receipt(tid, result, manual=manual) == DONE


def complete_with_receipt(tid: str, result: str = "", *, manual: bool = False) -> str | None:
    """Report a confirmed board transition. Only DONE means the task is complete."""
    from nova.checking.verification import verify
    task = get(tid)
    if not task:
        return None
    evidence = ({"ok": True, "state": "human_confirmed"} if manual
                else verify(task.get("acceptance", [])))
    with _lock:
        current=get(tid)
        if not current: return None
        if not manual and current.get('acceptance',[]) != task.get('acceptance',[]):
            evidence={'ok':False,'state':'needs_review','checks':[],
                      'reason':'Acceptance checks changed during verification; run them again.'}
        if evidence["ok"]:
            saved = _update(tid, status=DONE, result=result or "", verification=evidence,
                            waiting_on='', scheduling={'state':'completed','reason':evidence['state'],'at':_now()})
            return DONE if saved else None
        reason=evidence.get("reason", "Acceptance checks failed; inspect verification details before resuming.")
        saved = _update(tid, status=WAITING, proposed_result=result or "", verification=evidence,
                        waiting_on=reason, scheduling={'state':'waiting','reason':reason,'at':_now()})
        # Only a saved proposal with no checks to run has this known effect.
        # A failed check may itself have side effects. A changed check set is a race.
        if (saved and task.get("acceptance", []) == current.get("acceptance", []) == []
                and evidence.get("state") == "needs_review" and evidence.get("checks") == []):
            return "awaiting_review"
        return None


def scheduling(tid, state, reason):
    return _update(tid, scheduling={"state": state, "reason": reason, "at": _now()})


def set_acceptance(tid, checks):
    from nova.checking.verification import validate_checks
    return _update(tid, acceptance=validate_checks(checks))


@_locked
def wait(tid: str, waiting_on: str = "", *, whose_move: str = "", resume_when: str = "") -> bool:
    """Set a task aside. It keeps whose move it is and what would make it relevant again."""
    # Another deferral is not an answer. Keep a person's original turn and
    # marker intact even if their answer arrived before this duplicate call.
    # After an explicit resume, a new wait may have a different respondent.
    # What would bring it back may still change ("ask me again on Friday"), so that is kept.
    if waits_for(get(tid) or {}):
        if handed_on(tid, whose_move):
            return False
        return _update(tid, resume_when=resume_when.strip()[:300]) if (resume_when or "").strip() else True
    reason=waiting_on or "(unspecified)"
    return _update(tid, status=WAITING, waiting_on=reason, whose_move=(whose_move or "").strip()[:80],
                   resume_when=(resume_when or "").strip()[:300], parked_at=datetime.now().isoformat(),
                   parked_after=_last_said(),
                   scheduling={'state':'deferred','reason':reason,'at':_now()})


def handed_on(tid: str, whose_move: str = "") -> bool:
    """True when this call would give a task that waits for one person to another one."""
    from nova.thinking.principals import person
    waiting_for = waits_for(get(tid) or {})
    return bool(waiting_for) and person(whose_move) not in ("", "Nova", waiting_for)


def _last_said() -> dict:
    """The newest line in the chat record. Only what comes after it can answer something set aside now."""
    from nova.checking import witness
    row = next(iter(witness._rows(1)[-1:]), {})
    return {"timestamp": row.get("timestamp"), "author": row.get("author")} if row.get("timestamp") else {}


def waits_for(task: dict) -> str:
    """The person whose move it is (Cole, Claude, Astra), or '' for Nova herself or an outside event."""
    from nova.thinking.principals import person
    if task.get("status") != WAITING:
        return ""
    named = person(task.get("whose_move", ""))
    if named:
        return "" if named == "Nova" else named
    # Items parked before whose_move existed only say it in the reason ("Waiting for Cole's approval").
    found = "" if task.get("whose_move") else re.search(r"\b(Cole|Claude|Codex|Astra)\b", str(task.get("waiting_on") or ""))
    return person(found[1]) if found else ""


def resume(tid: str, because: str = "", quote: str = "") -> tuple:
    """Take a set-aside task back up. Returns (resumed, message).

    When it was someone's move, only that person's message about this item, sent after it was set aside,
    counts. The quote finds the message; the whole message is what gets kept, so a "do not" in front of the
    quoted words cannot get lost. Reopening is bookkeeping. It never stands in for a permission."""
    task = get(tid)
    if not task:
        return False, f"There is no task {tid}. Nothing changed."
    if task.get("status") != WAITING:
        return False, f"{tid} is {task.get('status')}, not waiting. Nothing changed."
    because = " ".join(str(because or "").split())
    if not because:
        return False, "Say what changed, in because. Nothing changed."
    who = waits_for(task)
    if not who:
        if not reopen(tid):
            return False, "Could not resume it."
        progress(tid, f"Resumed: {because[:300]}")
        return True, f"{tid} is open again: {task.get('title', '')}"
    answer, question = _answer(task, who, quote)
    if not answer:
        return False, (f"Still waiting: it is {_name(who)}'s move, and {question} Nothing changed. "
                       "If they have not answered this yet, leave it.")
    if len(answer) > MAX_ANSWER:  # never keep half of what someone said
        return False, (f"Still waiting: {_name(who)}'s message is too long to keep whole ({len(answer)} characters). "
                       "Nothing changed. Ask for a short answer about this item.")
    if not reopen(tid):
        return False, "Could not resume it."
    full = f'{_name(who)} said in full: "{answer}"' + (f' (answering my: "{question[-300:]}")' if question else "")
    progress(tid, f"Resumed: {because[:300]} {full}")
    return True, (f"{tid} is open again: {task.get('title', '')}. {full} Go by the whole message, and set it aside again if "
                  "they are still undecided. This only puts it back on your board. It is not a yes to anything you need to ask "
                  "them for.")


MAX_ANSWER = 900


# Words that say something is being decided or checked, not what it is about.
_ABOUT_NOTHING = set("""approve approval check confirm finish review a an and any are about after again all also answer ask asked at be before but by can choice choose could decide
decided decides deciding decision did do does done for from get go going good had has have he her him his how i if in is it its keep later
let like make may me more move my need new no not now of off ok okay on one open or our out pick picked question say said set she should
so some sure task tell than that the their them then there these they thing think this those to too up us use wait waiting want wants was
we were what when where whether which who why will with work would yes yet you your""".split())


def _about(*texts) -> set:
    words = re.findall(r"[^\W_]+", " ".join(str(t or "") for t in texts).casefold())
    return {re.sub(r"(?:ing|ed|es|s)$", "", w) if len(w) > 4 else w for w in words if len(w) > 1 and w not in _ABOUT_NOTHING}


def _spoken(row) -> str:
    return " ".join(re.split(r"speaking to you\]", str(row.get("content") or ""))[-1].split())


def _plain(text) -> str:
    text = str(text or "").translate(str.maketrans("\u2018\u2019\u201c\u201d", "''\"\""))
    return " ".join(text.split()).casefold().strip(" .!?,\"")


def _since_parked(task) -> tuple:
    """What was said after this was set aside, by order in the record. Times only decide when the marker is gone."""
    from nova.checking import witness
    rows, mark = witness._rows(400), task.get("parked_after") or {}
    if mark:
        for i in range(len(rows) - 1, -1, -1):
            if (rows[i].get("timestamp"), rows[i].get("author")) == (mark.get("timestamp"), mark.get("author")):
                return rows[:i + 1], rows[i + 1:]
    start = str(task.get("parked_at") or task.get("updated") or "")
    later = [r for r in rows if str(r.get("timestamp") or r.get("ts") or "") > start]
    return rows[:len(rows) - len(later)], later


def _answer(task, who, quote) -> tuple:
    """(his whole message, my question if the message needs it) or (None, why not)."""
    from nova.thinking.principals import person
    wanted = _plain(quote)
    if not wanted:
        return None, "their own words are needed as quote."
    before, rows = _since_parked(task)
    subject = _about(task.get("title"), task.get("notes"))
    # One shared word is chance ("the blue book" for "the blue banner"). Two, or the only one there is, is about it.
    names_it = lambda text: len(subject & _about(text)) >= min(2, len(subject))
    reason = "those words are not in anything they said since you set it aside."
    for i in range(len(rows) - 1, -1, -1):
        said = _spoken(rows[i])
        # A short word counts only as the whole message, never as letters inside another one.
        if person(rows[i].get("author")) != who or not (wanted in _plain(said) if len(wanted) >= 8 else wanted == _plain(said)):
            continue
        if names_it(said):
            return said, ""
        earlier = next((r for r in reversed(before[-1:] + rows[:i]) if r.get("author") not in ("", None, "System")), None)
        if earlier and person(earlier.get("author")) == "Nova" and names_it(_spoken(earlier)):
            return said, _spoken(earlier)
        reason = ("that message does not mention it, and neither did what you said right before it. "
                  "If you think it was an answer, ask them about this item by name.")
    return None, reason


def _name(who):
    return "Codex (GPT Astra)" if who == "Astra" else who


def parked_line(task: dict) -> str:
    """One line for something set aside: whose move, why, and what brings it back."""
    who = waits_for(task)
    line = (f"[{task.get('id', '?')}] {_resume_text(task.get('title', ''), 140)}. "
            f"{_name(who) + chr(39) + 's move' if who else 'Set aside'}: {_resume_text(task.get('waiting_on') or '?', 160)}")
    if task.get("resume_when"):
        line += f" Comes back when: {_resume_text(task['resume_when'], 160)}"
    return line + (f" (since {str(task['parked_at'])[:16].replace('T', ' ')})" if task.get("parked_at") else "")


def abandon(tid: str, reason: str = "") -> bool:
    reason=reason or "(no reason given)"
    return _update(tid, status=ABANDONED, abandon_reason=reason,
                   scheduling={'state':'abandoned','reason':reason,'at':_now()})


def reopen(tid: str) -> bool:
    return _update(tid, status=OPEN, waiting_on='', whose_move='', resume_when='',
                   scheduling={'state':'queued','reason':'Resumed for another attempt','at':_now()})


@_locked
def delete(tid: str) -> bool:
    """Remove a task from the board entirely. Nova herself never deletes (she completes
    or abandons, keeping history — see Design Principle #11); this exists only for Cole's
    manual board controls in the UI, where an explicit remove is sometimes wanted."""
    store = _load()
    if tid in store.get("tasks", {}):
        del store["tasks"][tid]
        _save(store)
        return True
    return False


def reprioritize(tid: str, priority: int) -> bool:
    try:
        return _update(tid, priority=int(priority))
    except Exception:
        return False


def apply_actions(actions: dict):
    """Apply Nova's agency verbs to the board. Returns (log, control) where control
    carries the non-board decisions ('switch' focus id, 'rest' reason) for the
    executive faculty to handle (active focus + rest live in autonomy_state, not here)."""
    log, control = [], {}
    made = {}                       # title(lower) -> new id, for in-batch parent references
    _existing = all_tasks()
    for c in (actions.get("create") or []):
        par = c.get("parent")
        # If `parent` isn't a real task id, it may be a reference to an umbrella created
        # EARLIER in this same batch — resolve it by that task's title (her id won't exist
        # yet when she writes the block). Falls through unchanged if it's already a real id.
        if par and par not in _existing:
            par = made.get(str(par).strip().lower(), par)
        tid = create(c.get("title", ""), c.get("notes", ""), c.get("priority", 3), par,
                     acceptance=c.get("acceptance"),
                     **{k: str(c.get(k) or "") for k in ("whose_move", "waiting_on", "resume_when")})
        made[(c.get("title", "") or "").strip().lower()] = tid
        _actual = (get(tid) or {}).get("parent")
        log.append(f"created {tid}" + (f" under {_actual}" if _actual else "") + f": {c.get('title','')}")
    for p in (actions.get("progress") or []):
        if progress(p.get("id", ""), p.get("note", ""), continuity=p.get("continuity")):
            log.append(f"progress {p.get('id')}: {(p.get('note') or '')[:60]}")
    for w in (actions.get("wait") or []):
        if wait(w.get("id", ""), w.get("waiting_on", ""), whose_move=w.get("whose_move", ""),
                resume_when=w.get("resume_when", "")):
            logged = get(w.get("id", "")) or {}
            log.append(f"waiting {w.get('id')}: {logged.get('waiting_on','')}")
        elif handed_on(w.get("id", ""), w.get("whose_move", "")):
            log.append(f"not handed on {parked_line(get(w['id']))}. Resume it with their words first.")
    for r in (actions.get("resume") or []):
        ok, message = resume(r.get("id", ""), r.get("because", ""), r.get("quote", ""))
        log.append(message if ok else f"not resumed {r.get('id')}: {message}")
    for a in (actions.get("abandon") or []):
        if abandon(a.get("id", ""), a.get("reason", "")):
            log.append(f"abandoned {a.get('id')}: {a.get('reason','')}")
    for d in (actions.get("complete") or []):
        if complete(d.get("id", ""), d.get("result", "")):
            log.append(f"completed {d.get('id')}")
    for r in (actions.get("reprioritize") or []):
        if reprioritize(r.get("id", ""), r.get("priority", 3)):
            log.append(f"reprioritized {r.get('id')} -> P{r.get('priority')}")
    if actions.get("switch"):
        control["switch"] = actions["switch"]
    if "rest" in actions:
        control["rest"] = actions.get("rest") or ""
    return log, control


def _children_map(tasks: dict) -> dict:
    """parent-id -> [child task dicts]. Tasks with no/dangling parent hang under None
    (top-level). Independent goals are simply separate top-level trees."""
    kids = {}
    for t in tasks.values():
        p = t.get("parent")
        p = p if (p in tasks) else None
        kids.setdefault(p, []).append(t)
    return kids


def render_board(active_id: str = None, max_notes: int = 1) -> str:
    """Nova's cognition view of her board as a TREE — umbrellas with their subtasks
    (and sub-subtasks) nested beneath, so she sees which work feeds what and why.
    Independent goals are separate top-level trees (e.g. 'do taxes' vs 'journal update').
    Settled tasks stay visible (compactly) so she never recreates or redoes them."""
    tasks = all_tasks()
    if not tasks:
        return ("YOUR BOARD is empty — no tasks yet. If something is worth doing, "
                "create it; if nothing is, that's fine.")
    kids   = _children_map(tasks)
    glyph  = {OPEN: "[ ]", WAITING: "[~]", DONE: "[x]", ABANDONED: "[-]"}
    order  = {OPEN: 0, WAITING: 1, DONE: 2, ABANDONED: 3}

    def _done_count(tid):
        ch = kids.get(tid, [])
        return sum(1 for c in ch if c.get("status") in (DONE, ABANDONED)), len(ch)

    L = []
    af = tasks.get(active_id) if active_id else None
    L.append(f"ACTIVE FOCUS: {active_id} — {af['title']}" if af
             else "ACTIVE FOCUS: none (you're not focused on anything right now)")
    L += ["", "YOUR BOARD (tree — subtasks nest under their parent; separate trees are "
          "independent goals):"]

    def _sortkey(t):
        return (order.get(t.get("status"), 9), t.get("priority", 3), t.get("created", ""))

    def render(t, depth, seen):
        tid = t["id"]
        if tid in seen or depth > 8:
            return
        seen.add(tid)
        ind = "  " * depth
        stat = t.get("status", OPEN)
        line = f"{ind}{glyph.get(stat,'[ ]')} {tid} [P{t.get('priority',3)}] {t['title']}"
        done, total = _done_count(tid)
        if total:
            line += f"  ({done}/{total} subtasks done)"
        if tid == active_id:
            line += "   <-- active"
        if stat == DONE and t.get("result"):
            line += f"  — {(t.get('result') or '')[:70]}"
        if stat == ABANDONED:
            line += f"  — dropped: {(t.get('abandon_reason') or '?')[:50]}"
        if stat == WAITING:
            who = waits_for(t)
            line += (f"  — {_name(who)}'s move" if who else "") + f"  — waiting on: {t.get('waiting_on','?')}"
            if t.get("resume_when"):
                line += f"  — comes back when: {t['resume_when']}"
        L.append(line)
        # last progress note only for OPEN leaves (concrete in-flight work)
        if stat == OPEN and not kids.get(tid):
            notes = (t.get("progress") or [])[-max_notes:]
            for n in notes:
                L.append(f"{ind}      ↳ {n.get('note','')}")
            if not notes:
                L.append(f"{ind}      ↳ (not started)")
        for c in sorted(kids.get(tid, []), key=_sortkey):
            render(c, depth + 1, seen)

    seen = set()
    for root in sorted(kids.get(None, []), key=_sortkey):
        render(root, 0, seen)
    return "\n".join(L)


CONTINUITY_START = "--- TASK CONTINUITY ---"
CONTINUITY_END = "--- END TASK CONTINUITY ---"


def _resume_text(value, limit):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    marker = " [shortened; read Tasking/tasks.json for the full record]"
    return text if len(text) <= limit else text[:max(0, limit - len(marker))] + marker[:limit]


def render_task_resume(task: dict, max_chars: int = 4200) -> str:
    """Render saved facts without inferring successful work from Nova's own notes."""
    limit = max(0, int(max_chars))
    continuity = task.get("continuity") or {}
    invalid = not isinstance(continuity, dict)
    if invalid:
        continuity = {}
    progress_notes = task.get("progress") or []
    last = next((entry for entry in reversed(progress_notes) if isinstance(entry, dict)), {})
    lines = [f"TASK [{task.get('id', '?')}] ({task.get('status', '?')}): " + _resume_text(task.get('title', ''), 250),
             "Objective / original notes: " + _resume_text(task.get('notes', ''), 650),
             "Acceptance criteria: " + _resume_text(task.get('acceptance') or [], 800),
             "Constraints: " + _resume_text(continuity.get('constraints') or [], 700),
             "Next step: " + _resume_text(continuity.get('next_step') or '(not recorded)', 500),
             "Last checkpoint (Nova-authored): " + _resume_text(last.get('note') or '(not recorded)', 450),
             "Recorded observations (not independent verification): " + _resume_text(continuity.get('observations') or [], 700)]
    if invalid:
        lines.append("Saved continuity is malformed; it was not modified.")
    if task.get('waiting_on'):
        lines.append("Waiting on: " + _resume_text(task['waiting_on'], 250))
    if task.get('workspace'):
        lines.append("Staged workspace: " + _resume_text(task['workspace'], 250))
    if task.get('verification'):
        lines.append("Last verification record: " + _resume_text(task['verification'], 350))
    return _resume_text("\n".join(lines), limit)


def render_resume_context(active_id=None, max_chars: int = 6000) -> str:
    """A fresh, read-only view of unfinished canonical tasks for any generation host."""
    limit = max(0, int(max_chars))
    if limit < 1000:
        return ""
    tasks = [task for task in all_tasks().values() if isinstance(task, dict)
             and task.get('status') in (OPEN, WAITING)]
    if not tasks:
        return ""
    # Someone else's move, or tied to a later moment: one line each, never presented as work to do.
    parked = [task for task in tasks if task.get('status') == WAITING and (waits_for(task) or task.get('resume_when'))]
    tasks = [task for task in tasks if task not in parked]
    parked.sort(key=lambda task: str(task.get('parked_at') or task.get('updated') or ''), reverse=True)
    aside = ""
    if parked:
        aside = ("SET ASIDE (not work for you now, and no reason to remind anyone. If one fits what is being said, "
                 "you may pick it up in your own words; resume_task makes it work again):\n")
        shown = 0
        for task in parked[:6]:
            line = "- " + parked_line(task) + "\n"
            if len(aside) + len(line) > limit // 2:
                break
            aside, shown = aside + line, shown + 1
        if shown < len(parked):
            aside += f"- and {len(parked) - shown} more on the board\n"
    if not tasks:
        return CONTINUITY_START + "\n" + aside + CONTINUITY_END
    limit -= len(aside)
    if active_id not in {task.get("id") for task in tasks}:
        active_id = None
    def priority(task):
        try:
            return int(task.get('priority', 3))
        except (TypeError, ValueError):
            return 3
    tasks.sort(key=lambda task: str(task.get('updated') or ''), reverse=True)
    tasks.sort(key=lambda task: (task.get('id') != active_id, task.get('status') != OPEN, priority(task)))
    intro = (CONTINUITY_START + "\nPersisted task state, not a new instruction or proof of completion. "
             "Answer the current request; resume compatible work without inventing missing details.\n"
             f"Active focus: {active_id or 'none'}; unfinished tasks: {len(tasks)}.\n")
    space = limit - len(intro) - len(CONTINUITY_END) - 2
    selected = tasks[:max(1, min(3, space // 600))]
    chunks = []
    for index, task in enumerate(selected):
        remaining = len(selected) - index - 1
        allocation = min(4200, space - remaining * 600)
        if allocation < 500:
            break
        chunk = render_task_resume(task, allocation)
        chunks.append(chunk)
        space -= len(chunk) + 2
    if len(chunks) < len(tasks):
        note = f"\n{len(tasks) - len(chunks)} additional unfinished task(s); read the canonical board for details."
        if len(note) + 2 <= space:
            chunks.append(note)
    return intro + "\n\n".join(chunks) + "\n" + aside + CONTINUITY_END
