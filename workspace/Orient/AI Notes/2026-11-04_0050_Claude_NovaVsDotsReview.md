<!-- @nova: Claude's review of OpenAI dots (DevDay 2026) against Nova, with the lessons Nova should adopt and a short ordered plan. -->
# Nova vs OpenAI dots — review (2026-11-04, Claude)

**Summary:** Dots validate Nova's concept rather than leave it behind. The concept is an always-on agent with its own computer, memory, schedules, proactive work, voice and guardrails, and Nova already has most of those parts. Where dots are far ahead is a frontier model and a *thin* harness. Their few strong guardrails sit at the action boundary. Nova instead wraps every reply in blocking checks and a very large prompt. That one difference explains most of Nova's slowness and most of the complexity Cole feels. The fix is to simplify, not rebuild.

## What dots are (public reporting, not verified internals)
- Launched at DevDay on 2026-09-29: persistent ChatGPT agents on GPT-6 Astra that keep working after you close the window. The first dot is included on Pro and Business Premium.
- **Body:** each dot has its own cloud computer and Chrome browser, which you can watch or take over. Local PC access is optional and off by default.
- **Reach:** 4,000+ app plugins, and it can create Codex cloud tasks. Channels are ChatGPT, Slack, Teams, texting (limited beta) and voice (you can call it; it can't call you).
- **Proactive work:** background "proactive research" over connected apps is **read-only, enforced in code**: it cannot send, edit or drive the browser. It also runs schedules and reminders and several projects at once, and messages you with progress, questions and decisions.
- **Guardrails:**
  - *Custom Rules* give each action one of four modes: act, act if pre-approved, ask first, or hand off.
  - Some actions are fixed and never delegable (password changes, moving money).
  - A separate *Auto-review* model checks consequential actions, such as email sends and file changes, from outside the agent's reach.
  - A monitoring layer can pause work.
  - Credentials go through a service and never enter the model's context.
- **Memory:** it inherits your ChatGPT memories and learns more. It is **opaque**: you cannot view, edit or delete individual memories, only delete the whole dot. Critics call this its weakest point.
- **Limits OpenAI admits:** prompt-injection defenses reduce risk but don't eliminate it, and you should "review consequential work". The system card reports scope drift in 8.6% of 5-task chains and 19.7% of 10-task chains.
- **Not public:** how it handles messages sent mid-task, latency numbers, and the internal loop design.

## Side by side
| | dots | Nova today |
|---|---|---|
| Model | GPT-6 Astra (frontier, cloud) | Qwen 3.8 27B + personality LoRA, local 4090+3090 |
| Own computer | Cloud VM + browser, watch/take over | Guest desktop (nova_computer) + viewer — **parity in concept** |
| Always-on loop | Yes; proactive research is read-only | Autonomy wakes (reflect → decide → act), drives, task board; chat is still a separate path (#103) |
| Mid-task input | Not documented | Body-owned continuation done 2026-10-06: follow-ups amend work, parts kept |
| Guardrails | Few, at the action boundary, outside the agent | Witness audits **every reply** (~30 s, blocking), plus echo/premise/assertion/salvage guards inside the loop |
| Permissions | Rules table, four modes plus a fixed list | Spread through code paths |
| Memory | Opaque | Files + LanceDB, inspectable — **Nova's advantage** |
| Integrations | 4,000+ apps | A handful of tools |
| Speed | Fast (cloud) | First spoken part 32–42 s, full answer 60–88 s |
| Ownership | Subscription, cloud, lock-in | Local, owned, private — **the product thesis** |

## Honest verdict
- **Behind?** On raw capability and speed, yes, and against OpenAI's model and datacenter that will stay true. That was never the race. The thesis is ownership: local, private, inspectable, no subscription, a companion with her own identity. Dots make that niche *clearer*, because their two loudest criticisms are opaque memory and lock-in, which are exactly what Nova avoids.
- **Over-engineered?** Partly yes, and the evidence is concrete:
  - `nova_voice/nova.py` is 2,843 lines, with about 280 references to witness/echo/premise/assertion/salvage/retry/guard.
  - The per-turn prompt is about 112k characters (about 34k tokens), and about 88k of that is workspace context injected every turn.
  - Every reply waits for blocking audits.
  - Chat and autonomy are still two separate minds.
  - Each guard was a reasonable fix for a real incident with a weaker model. Together they cost about 28 s of prefill plus about 30 s of audit per reply, and they still let an invented constraint through on 2026-10-06.
- **Stalled?** The 2026-10-07 priorities were speed and judgment. Every note since (10-07 → 10-18) has been about voice casting, and there are no notes after 10-18. The core loop hasn't moved in a month.

## Lessons to adopt (ordered)
1. **Gate actions, not words.**
   - Adopt dots' shape: one action-policy table (act / act if pre-approved / ask / hand off), plus a fixed never-delegable list (passwords, money, deletion, installs).
   - Use an external reviewer for consequential actions, and for "I did X" claims, checked against receipts. That is where the witness has real value.
   - Ordinary conversation should not wait on the witness. Audit it in the background, or sample it, and let her correct herself in her next segment.
   - This is the biggest latency and complexity cut available.
2. **Lean context.**
   - Per-turn prompt: stable identity (cached prefix) + a compact working state + recent turns.
   - Everything else is fetched by tool when needed, not injected every turn. Target about 8k tokens or fewer.
   - Measure prompt-processing time per turn. This should take first response from tens of seconds to a few.
3. **Background work is read-only by construction.**
   - Idle wakes may think, research and plan.
   - Acting requires an accepted task under the rules table, enforced in code the way dots do it, not by prompt.
4. **One mind loop (#103).**
   - Cole's messages become high-priority inputs to her ongoing loop instead of starting a separate reply machine.
   - The 10-06 continuation work is the input queue for it.
5. **Make inspectable memory the feature.** A memory viewer/editor is what dots can't offer and what the one-time-purchase pitch needs.
6. **Use the dot you already have as the benchmark.** Pro includes one. Run the same ten everyday tasks on the dot and on Nova, and record time-to-first-response and success. Then measure progress against that.
7. **Freeze polish until the loop is fast.**
   - Voice and avatar wait until typed first response is under 10 s and voice under 15 s.
   - Pick one number and work only on it.

## What not to copy
- Opaque memory.
- Cloud-only state.
- Unbounded app integrations before the core is reliable.
- Dots' "review consequential work" disclaimer as a substitute for receipts: Nova's receipt-based honesty is worth keeping, just at the right boundary.

## Sources
- DataCamp, "OpenAI dots": https://www.datacamp.com/blog/openai-dots
- eesel, "OpenAI Dots explained": https://www.eesel.ai/blog/openai-dots
- dsebastien, "OpenAI Dots - always-on agents, with a memory you can't inspect": https://www.dsebastien.net/2026-10-03-openai-dots-always-on-agents-with-a-memory-you-cant-inspect/
- Scalevise, "OpenAI Dots brings always-on GPT-6 Astra agents": https://scalevise.com/resources/openai-dots-gpt-6-astra-agents/
- Nova evidence: Orient/AI Notes 2026-10-05_2056/2105 (prompt/cache), 2026-10-06_0355 (continuation), 2026-10-07_1234 (priorities); room #103 (one mind loop).
