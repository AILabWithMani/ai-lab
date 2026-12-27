# Results: which quant for Claude Code (AI Lab #23, runs 2026-12-25/27, DGX Spark)

**Setup.** Same model at four sizes: Qwen4-35B-A3B, Unsloth GGUF UD-Q2_K_XL (27.7 GB), UD-Q3_K_XL (30.9),
UD-Q4_K_XL (36.2, the #21/#22 file), Q8_0 (60.0). llama.cpp `llama-server` (same build as #21/#22), thinking off
(`--reasoning-budget 0`), 64K context (`-c 65536`, `CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536`), one slot, same sampling.
Claude Code, clean settings, `claude -p <task> --dangerously-skip-permissions`. Claude (cloud, signed in) as the
reference. Runner: `~/ai-lab-demo/23/run.py`; numbers: `agg23.py`; server timing lines from `server-<quant>.log`.

**Tasks ("tasks v2").** TinyDB (github.com/msiemens/tinydb @ 378f4af, MIT), ~2,200 source lines, 261 tests. 10 tasks,
each checked by a hidden test the agent never sees (fails on the untouched project, passes with the reference fix,
project suite stays green: `verify.py` 10/10). One planted bug (t05, the misleading trace). 3 trials per task.

## Scoreboard (30 runs each)

| | File | Passed | Min per task | Steps | Tool errors / run | Said done, test failed | Reading tok/s | Writing tok/s |
|---|---|---|---|---|---|---|---|---|
| Claude (cloud) | – | **30/30** | 2.46 | 11 | 0.2 | 0 | – | – |
| Q8_0 | 60.0 GB | **14/30** | 15.29 | 38 | 1.1 | 5 | 1,367 | 47.5 |
| UD-Q4_K_XL | 36.2 GB | **18/30** | 12.64 | 39 | 0.8 | 3 | 1,745 | 51.5 |
| UD-Q3_K_XL | 30.9 GB | **19/30** | 14.48 | 44 | 1.7 | 0 | 1,846 | 53.9 |
| UD-Q2_K_XL | 27.7 GB | **15/30** | 13.85 | 44 | 1.8 | 5 | 1,825 | 58.4 |

Reading/writing speed = all prompt-eval / eval tokens over their time in that quant's server log (one run's
requests: reading includes cache hits' short re-reads, so it's an average, not a peak).

## Per task (passes of 3)

| task | Claude | Q8 | Q4 | Q3 | Q2 |
|---|---|---|---|---|---|
| t01_hooks (feature) | 3 | 3 | 3 | 2 | 3 |
| t02_gzip (feature) | 3 | 2 | 3 | 3 | 3 |
| t03_atomic (real bug) | 3 | 3 | 1 | 3 | **0** |
| t04_rename (7 files) | 3 | 3 | 3 | 3 | 3 |
| t05_trace (misleading trace) | 3 | 2 | 3 | 3 | 2 |
| t06_perf (timed) | 3 | 1 | 2 | 2 | 1 |
| t07_transaction (hard) | 3 | 0 | 0 | 0 | 0 |
| t08_multiproc (hard) | 3 | 0 | 0 | 0 | 0 |
| t09_cli (judgement) | 3 | **0** | 3 | 3 | 3 |
| t10_index (hard, timed) | 3 | 0 | 0 | 0 | 0 |

## What broke first

1. **The context window, not the bits.** Claude Code stopped with *"Autocompact is thrashing: the context refilled
   to the limit within 3 turns of the previous compact, 3 times in a row"* in 45 of the 120 local runs (Q8 12, Q4 10,
   Q3 13, Q2 10). Only 4 of those 45 passed. It hit **every quant** on t07, t08 and t10 (34 of their 36 runs), often
   before any code was written (empty diff: Q8 8 runs, Q4 5, Q3 8, Q2 7). Same file, same model: at 64K, these
   three tasks don't fit, whatever the quant. But the control (Q4 at 128K, below) still passed 0/9: the context limit
made it stop early; it didn't cause the failure.
2. **On the 7 tasks that fit, the quants are close:** Q3 19/21, Q4 18/21, Q2 15/21, Q8 14/21. With 3 trials a task,
   one or two runs either way is noise. Two failures repeat 3 of 3 and are not noise:
   - **Q2, t03 (the real atomic-update bug):** all three runs made the same fix, a *shallow* copy, so a nested list
     changed by a failed update stays changed (`tags ['a','z']` instead of `['a']`). All three said "done". Q3 and Q8
     passed 3/3, Q4 1/3. The smallest quant missed the one detail that makes the fix correct.
   - **Q8, t09 (CLI):** all three runs treat `find TABLE` with no `FIELD=VALUE` as "match everything" and exit 0. The
     task writes the syntax as `find TABLE FIELD=VALUE [FIELD=VALUE ...]` and says wrong arguments exit 2. Q3 missed
     the same check once; Q4 and Q2 never. A narrow reading of the spec, consistent for Q8. (Kept as written, user
     decision 12-26; shown on screen as a "what broke" example.)
3. **Smaller quants write more.** Average tokens written per run: Q8 6,804, Q4 7,006, Q3 8,297, Q2 9,366 (+34% vs
   Q4), and about twice the tool errors (Q2 1.8, Q3 1.7 vs Q4 0.8, Q8 1.1 per run; mostly Bash). So Q2's 13% faster
   writing (58.4 vs 51.5 tok/s) is spent on extra words and retries: Q2 took 13.85 min per task, Q4 12.64.
4. **"Done" when it wasn't:** Q8 5, Q2 5, Q4 3, Q3 0 runs ended with the agent saying it succeeded while the hidden
   test failed. Claude 0.

## Speed

- Writing: Q2 58.4 → Q3 53.9 → Q4 51.5 → Q8 47.5 tok/s. Q8 is only ~8% slower than Q4 at writing despite a
  file 66% larger: the model is a mixture of experts with ~3 B active parameters, so each token reads only a small
  slice of the file. (Contrast: #05's dense 8B model, where 4-bit was ~3× faster than 16-bit.)
- Reading: Q8 is the outlier, 1,367 vs ~1,750-1,850 tok/s for the others.
- Minutes per task include steps and retries: Q4 fastest (12.64), then Q2 (13.85), Q3 (14.48), Q8 (15.29).

## Everyday set (video 21's 10 tasks, ×1 per quant)

**Every quant 10/10.** Minutes per task: Q4 0.8, Q2 1.1, Q3 1.1, Q8 1.5 (`extras2.log`, `runs-everyday/`). On the
easy tasks the quant changes nothing but time. (A first pass stopped after 4 tasks: both sets have a `t05_trace`, so
the hard set's setup patch hit the wrong project; fixed in run.py, the 6 missing tasks re-run 12-27.)

## Control: Q4 with 128K context on t07, t08, t10 (×3, 2026-12-27)

Arm `q4big` (`ctx.log`): only `-c 131072` and `CLAUDE_CODE_MAX_CONTEXT_TOKENS=131072` differ from Q4.

| run | passed | min | steps | timed out (60 min) | lines added |
|---|---|---|---|---|---|
| t07_transaction 1/2/3 | no/no/no | 60.0/60.0/55.9 | 481/601/584 | yes/yes/no | 430/399/0 |
| t08_multiproc 1/2/3 | no/no/no | 41.1/60.0/36.1 | 271/343/217 | no/yes/no | 725/337/690 |
| t10_index 1/2/3 | no/no/no | 60.0/60.0/60.0 | 434/136/324 | yes/yes/yes | 765/324/600 |

**0/9.** No run hit "Autocompact is thrashing" (0 of 9, vs 10 of Q4's 30 runs at 64K). With room, the model wrote
code and kept going for 136-601 steps, mostly until the hour ran out, and still failed: thread isolation (t07),
lost writes and a stale read (t08: 93 of 200 jobs; a document that should be gone), and an index that was slower
than the scan (t10: 2,000 lookups in 26.7 s, limit 1.5 s). **More context changed how it failed, not whether.**
These three tasks are beyond this model at any quant; Claude passed them 9/9 in 3.8-10.2 min.

## Recordings (real terminals, `~/ai-lab-demo/23/rec/`)

- `t03_atomic-{q2,q3,q4,q8}.mp4`, typed into a real shell with that quant served (`rec.sh`, `termrec/record23.sh`),
  2026-12-26 23:02-23:45 UTC. Agent time: Q2 414 s, Q3 807 s, Q4 561 s, Q8 458 s. **All four passed the hidden test
  on camera, Q2 included,** though Q2 failed this task 0/3 in the scored runs: one run is a coin toss, which is why
  the scoreboard uses 3 trials. Say so on screen; never present the recording as typical.
- `t09_cli-q8.mp4` (12-27 00:2x UTC): Q8 **passed** the CLI task on camera, though it failed it 3/3 in the scored
  runs. Second coin toss. For the "what broke" scene use the scored runs' own hidden-test output
  (`runs/q8/t09_cli-{1,2,3}/test.txt`, identical failure each time), labelled as such.

## Limits

One model, one runtime (llama.cpp), one machine, thinking off, 64K context. 3 trials per task: differences of 1-2
passes are not meaningful. Unsloth's dynamic quants (UD-*) keep some layers at higher precision; Q8_0 is plain.
Claude Code prints a "cost" for local runs by pricing tokens as Claude's; ignore it.
