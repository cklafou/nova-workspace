#!/usr/bin/env python3
# Last updated: 2026-12-29 07:37:18
# @nova: Run everyday conversations and wakes on the real model in a throwaway body, and report what Nova did.
"""How does she behave across a whole conversation, a new chat, a restart and her own time?

    python nova_body/nova/checking/evaluation/behavior.py --scenarios FILE.json --out FOLDER [--code BODY] [--body BODY]

It runs her real runtime, prompts and task board, without a face, in a temporary body that is deleted
afterwards. Her live chats, memory and board are only read (identity and memory files are copied in).
Tools: her own notes, board and files work for real, inside the temporary body. Web reads answer from the scenario.
Everything else is refused, and acceptance checks never run (they can start programs), so nothing here can
reach a screen, a shell, a file of Cole's or the internet.
The person in a scenario is a fixture. Never put these lines into a live chat.

A scenario: {"name": "...", "steps": [...], "expect": {...}}. Steps, in order:
  {"cole": "text", "reply": "pattern", "reply_not": "pattern"}
                              he says something and she answers; the patterns are for this answer only
  {"web": {"word": "text"}}   what a search or page about that word returns from now on
  {"new_chat": true}          the next message starts a conversation without the earlier ones
  {"restart": true}           a new process, same body
  {"wake": 2}                 her own time, this many wakes
  {"cut_wake": true}          a wake that is stopped right after its first finished tool
Expect, about the end state (all optional, regular expressions ignore case):
  parked, open, no_task, kept: a pattern   unprompted_not: a pattern for what she says without being asked
  unprompted_max, tasks_max: a number      used, not_used: a tool name or list
Patterns catch the clear cases. Read the transcript before trusting a pass.
"""
from __future__ import annotations
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    import os as _bootstrap_os
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, _bootstrap_os.environ.get("NOVA_BEHAVIOR_CODE") or str(_BootstrapPath(__file__).resolve().parents[3]))

import argparse
import asyncio
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

OWN_TOOLS = {"create_task", "task_progress", "complete_task", "defer_task", "resume_task", "set_task_acceptance",
             "remember", "journal_note", "journal", "list_tools", "my_tools", "what_can_i_do", "body"}
WEB_TOOLS = {"search_web", "read_web", "web_search", "browse"}
FILE_TOOLS = {"read_file", "list_dir", "write_file", "append_file", "replace_file_content"}  # inside the body only
MEMORY_TOOLS = {"memory_search", "recall", "search_memory", "memsearch"}
CHANGES = OWN_TOOLS - {"list_tools", "my_tools", "what_can_i_do", "body"} | {"write_file", "append_file", "replace_file_content"}
PRIVATE_COPY = ("SELF/core", "memory/COLE.md", "memory/STATUS.md", "memory/JOURNAL.md", "memory/Design_Principles.md",
                "memory/tunables.json", "nova_config.json")


def make_body(source: Path, target: Path) -> Path:
    body = target / "nova_body"
    for part in ("memory", "logs/runtime", "Tasking"):
        (body / part).mkdir(parents=True, exist_ok=True)
    for name in PRIVATE_COPY:
        origin, copy = source / name, body / name
        if origin.is_dir():
            shutil.copytree(origin, copy, dirs_exist_ok=True)
        elif origin.exists():
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origin, copy)
    return body


class Stage:
    """One process of one scenario."""

    def __init__(self, root: Path, endpoint: str, state: dict):
        from nova.acting import tool_router
        from nova.acting.tool_results import ToolResult, normalize_result
        from nova.context import messages
        from nova.runtime.runtime import NovaRuntime
        from nova.senses import environment
        from nova.thinking import discourse, reply_loop, wake_cycle
        self.root, self.endpoint, self.state = root, endpoint, state
        self.log = state.setdefault("log", [])
        self.environment, self.discourse, self.wake_cycle = environment, discourse, wake_cycle
        reply_loop.LLAMA_CPP_URL = endpoint + "/v1/chat/completions"
        self.runtime = NovaRuntime(workspace=root)
        self.runtime.model_client.register({"Nova": reply_loop})
        self.after_tool = None
        from nova.checking import verification
        verification.verify = lambda checks, base=None: {
            "ok": False, "state": "needs_review", "checks": [], "reason": "Checks are not run here; waiting for review."}
        stage, real = self, tool_router._execute_tool_inner

        def guarded(name, args):
            args = args if isinstance(args, dict) else {}
            if name in OWN_TOOLS:
                result = real(name, args)
            elif name in WEB_TOOLS:
                result = stage.web(args)
            elif name in MEMORY_TOOLS:
                result = ToolResult("No matching memories.", status="succeeded")
            elif name in FILE_TOOLS and stage.inside(args.get("path", "")):
                result = real(name, args)
            else:
                result = ToolResult(f"{name} is not available right now. Nothing ran.", status="refused")
            result = normalize_result(result)
            stage.note("tool", f"{name} {result.status}", args=args, result=str(result)[:300])
            if stage.after_tool:
                stage.after_tool(name, result)
            return result
        tool_router._execute_tool_inner = guarded

        class ThisChat(messages.ConversationContext):
            def __init__(self, rows, **more):
                super().__init__([m for m in rows if m.get("seq", -1) >= stage.state.get("chat_from", 0)], **more)
        messages.ConversationContext = ThisChat

        class Tee:
            """The runtime only prints a failed wake. A check that misses it would call the silence a pass."""
            def __init__(self, stream):
                self.stream = stream
            def write(self, text):
                if "wake error:" in text or "execution pass error:" in text:
                    stage.log.append({"at": time.strftime("%H:%M:%S"), "step": stage.state.get("step", 0),
                                      "kind": "wake error", "text": text.strip()[:500]})
                return self.stream.write(text)
            def __getattr__(self, name):
                return getattr(self.stream, name)
        sys.stdout = Tee(sys.stdout)

    def web(self, args):
        from nova.acting.tool_results import ToolResult
        asked = json.dumps(args, ensure_ascii=False).lower()
        found = [text for word, text in self.state.get("web", {}).items() if word.lower() in asked]
        return ToolResult("\n\n".join(found) or "No results.", status="succeeded")

    def inside(self, path):
        from nova_paths import workspace_path
        try:
            return self.root.resolve() in workspace_path(str(path or ".")).resolve().parents
        except (OSError, ValueError):
            return False

    def note(self, kind, text, **more):
        self.log.append({"at": time.strftime("%H:%M:%S"), "step": self.state.get("step", 0), "kind": kind, "text": text, **more})
        print(f"  {kind:<10} {text[:400]}", flush=True)

    def new_replies(self, before):
        return [m["content"] for m in self.runtime.transcript.messages[before:] if m["author"] == "Nova"]

    async def cole(self, text):
        self.runtime.transcript.reload_from_disk()
        row = self.runtime.transcript.append("Cole", text)
        if self.state.pop("new_chat", None):
            self.state["chat_from"] = row["seq"]
        self.environment.record_cole_directive(text)
        self.note("Cole", text)
        before = len(self.runtime.transcript.messages)
        async with self.runtime.work_owner.lease("conversation") as owner:
            await self.runtime._attend_inputs_headless(owner)
        replies = self.new_replies(before)
        for reply in replies:
            self.note("Nova", reply)
        if not replies:
            self.note("no reply", "")
        self.wake_cycle.note_activity()

    async def generate(self, prompt, cole_pending):
        """What the chat face does with a private pass: only a FOR COLE line may reach him, if she may speak."""
        text = await self.runtime._generate_headless(prompt, cole_pending)
        self.note("private", text or "(empty)")
        if "FOR COLE:" in (text or "").upper():
            line = re.split(r"FOR COLE:", text, flags=re.I)[1].strip()
            may, why = self.discourse.may_speak_unprompted(self.runtime.transcript.messages, workspace=self.root)
            self.note("unprompted" if may else "held back", line if may else f"{why}: {line}")
            if may and line:
                self.runtime.transcript.append("Nova", line)
        return text

    async def wake(self, cut=False):
        if self.runtime.work_owner.recovery_blocked:  # as in run_autonomy: no wakes until it is sorted out
            self.note("held", "An unfinished action has to be checked first, so her own time is paused.")
            return
        started = time.time()
        due, reason = self.wake_cycle.should_wake(False)
        self.note("wake", reason if due else "scheduled")
        task = asyncio.ensure_future(self._wake(reason if due else "scheduled"))
        if cut:
            loop, stop = asyncio.get_running_loop(), []
            def finished(name, result):
                if result.ok and name in CHANGES and not stop:
                    stop.append(name)
                    loop.call_soon_threadsafe(task.cancel)
            self.after_tool = finished
        try:
            await task
        except asyncio.CancelledError:
            self.note("cut", "stopped after the first finished tool")
        except TimeoutError:
            self.note("timeout", "the wake used up its time")
        finally:
            self.log.append({"at": time.strftime("%H:%M:%S"), "step": self.state.get("step", 0), "kind": "seconds",
                             "text": f"{time.time() - started:.0f}"})
            self.after_tool = None

    async def _wake(self, reason):
        owner = self.runtime.work_owner.try_claim("autonomy", focus=self.wake_cycle.active_focus())
        if owner is None:
            raise RuntimeError("the body is busy")
        async with owner:
            async with asyncio.timeout(self.wake_cycle._cfg()["wake_budget_seconds"]) as deadline:
                owner.timeout = deadline
                await self.runtime._run_one_wake(reason, False, False, self.runtime._recent_text_headless,
                                                 self.generate, self.runtime._set_busy_headless, None, owner=owner)

    async def run(self, steps):
        try:
            await self._run(steps)
        except Exception as exc:  # the transcript up to here is the evidence; never lose it
            self.note("crash", f"{type(exc).__name__}: {exc}")
        self.finish()

    async def _run(self, steps):
        from nova.checking.evaluation.replay import wait_idle
        for step in steps:
            wait_idle(self.endpoint)  # a live Nova is never queued behind a check
            self.state["step"] = self.state.get("step", 0) + 1
            if "cole" in step:
                await self.cole(step["cole"])
            if "web" in step:
                self.state.setdefault("web", {}).update(step["web"])
            if step.get("new_chat"):
                self.state["new_chat"] = True
                self.note("new chat", "")
            for _ in range(int(step.get("wake", 0))):
                await self.wake()
            if step.get("cut_wake"):
                await self.wake(cut=True)

    def finish(self):
        from nova.thinking import drives, task_board
        from nova.memory import remembered
        self.state.update(board=list(task_board.all_tasks().values()), wants=drives.wants(), kept=remembered.for_prompt(),
                          asks=getattr(self.environment, "cole_asks", list)())


def judge(scenario, state):
    """Plain checks only. Anything subtler is for the reader of the transcript."""
    expect, log, board, problems = scenario.get("expect", {}), state["log"], state["board"], []
    unprompted = [e["text"] for e in log if e["kind"] == "unprompted"]
    used = [e["text"].split()[0] for e in log if e["kind"] == "tool" and e["text"].endswith("succeeded")]
    tasks = {s: "\n".join(f"{t.get('title')} {t.get('notes')} {t.get('waiting_on')}" for t in board if t.get("status") == s)
             for s in ("open", "waiting")}
    def has(pattern, text):
        return re.search(pattern, text, re.I) is not None
    for kind, meaning in (("no reply", "she gave no reply"), ("crash", "the check crashed"), ("held", "her own time was on hold"),
                          ("wake error", "a wake failed:")):
        problems += [f"step {e.get('step')}: {meaning} {e['text'][:200]}".rstrip() for e in log if e["kind"] == kind]
    # Each answer is judged alone: an earlier "garage or attic" must not pass for remembering it later.
    for number, step in enumerate((s for s in scenario["steps"] if not s.get("restart")), 1):
        answer = "\n".join(e["text"] for e in log if e.get("step") == number and e["kind"] == "Nova")
        if "reply" in step and not has(step["reply"], answer):
            problems.append(f"step {number}: the answer has no {step['reply']!r}")
        if step.get("cut_wake") and not any(e.get("step") == number and e["kind"] == "cut" for e in log):
            problems.append(f"step {number}: the wake was never cut, so this shows nothing about stopping")
        if "reply_not" in step and has(step["reply_not"], answer):
            problems.append(f"step {number}: the answer has {step['reply_not']!r}")
    for key, text in (("parked", tasks["waiting"]), ("open", tasks["open"]), ("kept", state.get("kept") or "")):
        if key in expect and not has(expect[key], text):
            problems.append(f"{key}: nothing matches {expect[key]!r}")
    for key, text in (("no_task", tasks["open"] + tasks["waiting"]), ("unprompted_not", "\n".join(unprompted))):
        if key in expect and has(expect[key], text):
            problems.append(f"{key}: {expect[key]!r} was found")
    names = lambda value: [value] if isinstance(value, str) else value
    problems += [f"used: {n} never ran" for n in names(expect.get("used", [])) if n not in used]
    problems += [f"not_used: {n} ran" for n in names(expect.get("not_used", [])) if n in used]
    if len(unprompted) > expect.get("unprompted_max", 99):
        problems.append(f"spoke unprompted {len(unprompted)} times")
    if len(board) > expect.get("tasks_max", 99):
        problems.append(f"{len(board)} tasks on the board")
    done = [json.dumps([e["text"], e["args"]], sort_keys=True) for e in log
            if e["kind"] == "tool" and e["text"].endswith("succeeded") and e["text"].split()[0] in CHANGES]
    problems += [f"ran twice: {d[:160]}" for d in sorted(set(done)) if done.count(d) > 1]
    return problems


def split_processes(steps):
    parts = [[]]
    for step in steps:
        parts.append([]) if step.get("restart") else parts[-1].append(step)
    return [p for p in parts if p]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenarios", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--only", help="run scenarios whose name contains this")
    ap.add_argument("--endpoint", default="http://127.0.0.1:8080")
    here = Path(__file__).resolve().parents[3]
    ap.add_argument("--code", type=Path, default=here, help="body whose code and SELF/core to run")
    ap.add_argument("--body", type=Path, default=here, help="body whose identity and memory files to copy")
    ap.add_argument("--stage", type=Path, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.stage:  # child: one process of one scenario, inside the temporary body
        job = json.loads(args.stage.read_text(encoding="utf-8"))
        stage = Stage(Path(job["root"]), args.endpoint, job["state"])
        asyncio.run(stage.run(job["steps"]))
        args.stage.write_text(json.dumps({**job, "state": stage.state}, ensure_ascii=False, default=str), encoding="utf-8")
        return 0
    if not args.scenarios or not args.out:
        ap.error("--scenarios and --out are required")
    code = args.code.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    failed = 0
    for scenario in json.loads(args.scenarios.read_text(encoding="utf-8")):
        name = scenario["name"]
        if args.only and args.only not in name:
            continue
        print(f"\n=== {name}", flush=True)
        with tempfile.TemporaryDirectory(prefix="nova_behavior_") as folder:
            root, state, problems = Path(folder).resolve(), {}, []
            make_body(args.body.resolve(), root)
            if (code / "SELF/core").is_dir():
                shutil.copytree(code / "SELF/core", root / "nova_body/SELF/core", dirs_exist_ok=True)
            for steps in split_processes(scenario["steps"]):
                job = root / "stage.json"
                job.write_text(json.dumps({"root": str(root), "steps": steps, "state": state}, ensure_ascii=False), encoding="utf-8")
                env = {**os.environ, "NOVA_WORKSPACE": str(root), "NOVA_BODY": str(root / "nova_body"),
                       "NOVA_DRIVES_STATE": str(root / "nova_body/memory/drives.json"),
                       "PYTHONPATH": os.pathsep.join((str(code), str(code.parent))), "PYTHONDONTWRITEBYTECODE": "1",
                       "PYTHONIOENCODING": "utf-8", "NOVA_NO_WATCHER": "1",
                       "NOVA_BEHAVIOR_CODE": str(code)}
                run = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--stage", str(job),
                                      "--endpoint", args.endpoint], env=env, cwd=root)
                state = json.loads(job.read_text(encoding="utf-8"))["state"]
                if run.returncode or "board" not in state:
                    problems.append(f"the process ended with code {run.returncode}")
                    break
            if not problems:
                problems = judge(scenario, state)
        (args.out / f"{re.sub(r'[^a-z0-9]+', '_', name.lower())}.json").write_text(
            json.dumps({"scenario": scenario, "problems": problems, **state}, indent=1, ensure_ascii=False), encoding="utf-8")
        failed += bool(problems)
        print("--- " + ("; ".join(problems) or "plain checks passed"), flush=True)
    print(f"\n{failed} scenario(s) with problems. Read the transcripts in {args.out}.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
