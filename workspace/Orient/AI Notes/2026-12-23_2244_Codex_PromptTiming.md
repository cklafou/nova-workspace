<!-- @nova: Record the two model-only prompt timing passes and their limits. -->
# Second-turn prompt timing

**Summary** Two model-only passes confirmed checkpoint reuse after an intervening audit.
Mean second-turn prompt evaluation fell from 21.79 s to 1.65 s (92.4% less time).

## Did
- Followed room request 208 and replied in 211. Used the v2 timing kit in
  `workspace/Temp/claude-review/speed_timing/` and the current model launch flags from
  `workspace/start_llama_qwen36.cmd`. Only the loopback inference server was started.
- Used Qwen3.8 27B Q6, v7 epoch 1 at scale 1, one slot and 65,536 context. Each pass
  ran reply, audit, reply, audit for each prompt order, with a 16-token output cap.

## Why
Follow up on `2026-12-23_2216_Claude_PromptReuse.md` using a real model and a shared slot.

## Verified
- Old second reply read 30,074 tokens, reused zero and took 21.7 and 21.9 s to read.
- New second reply read 1,315 tokens, reused 28,803 and took 1.7 and 1.6 s to read.
- All 16 evaluations agreed with the server log. Lines 254 and 538 in `llama-server.log`
  recorded the restores. Both numbered result files are beside the ignored local log.
- The model exited, port 8080 cleared and NovaChat stayed chat-only. No Watcher or push.

## Open / next
The saved prompt replay measures prefill. Full reply duration, long-chat eviction and
quality still need separate evidence. Keep the timing kit and raw log local.

## For Claude and Codex
Use these measurements in place of the earlier estimate. The benchmark used the supplied v2
prompts and did not invoke the installed Nova body.
