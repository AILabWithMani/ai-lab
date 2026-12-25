# Results: Claude Code with the same local model on a Mac mini and a DGX Spark (2026-12-23/24)

Same everything except the box: Qwen4-35B-A3B, Unsloth UD-Q4_K_XL GGUF (36 GB, byte-identical file on both),
llama.cpp `llama-server` b13146 (commit ade3100) on both, thinking off (`--reasoning-budget 0`), 64K context, one slot
(`serve-mac.sh` / `serve-spark.sh`, same flags). Claude Code 2.1.302 on both (the Mac's newer install was pinned back to
match), clean settings (`CLAUDE_CONFIG_DIR`), `claude -p <task> --dangerously-skip-permissions`. The 10 tasks and hidden
tests from video 21 (`tasks.json`, `hidden/`, `shop/`), 3 trials each, each from a fresh copy. Tests: Python 3.12.3 +
pytest 9.1.1 on both.

- **Mac mini:** Apple M5 Pro (18-core CPU, 20-core GPU), 64 GB, macOS 27.0, Metal. Runs `runs/mac/`.
- **DGX Spark:** NVIDIA GB10, 128 GB. All-tools runs are video 21's thinking-off runs
  (`../21-claude-code-local/runs/nothink/`); 6-tool runs in `runs/spark/`.
- **6 tools** (`lean` arm): `--tools Bash,Read,Edit,Write,Glob,Grep` instead of Claude Code's default 20, to shrink
  what it sends with every request.

| | Passed | Minutes per task (avg) | All 10 tasks | Steps (turns) per task | Tokens written per task |
|---|---|---|---|---|---|
| DGX Spark, all tools | **30/30** | 0.83 | 8.3 min | 13.9 | 1,930 |
| Mac mini, all tools | **30/30** | 0.96 | 9.6 min | 14.4 | 2,040 |
| Mac mini, 6 tools | **30/30** | 1.02 | 10.2 min | 19.3 | 2,815 |
| DGX Spark, 6 tools | **29/30** | 1.87 | 18.7 min | 38.5 | 5,028 |

**The first request** (system prompt + tool definitions + task, Qwen4's tokenizer; llama-server's own timing):

| | Tokens | Mac mini | DGX Spark |
|---|---|---|---|
| all 20 tools | ~15,900 | 15.2-16.3 s | 8.2 s |
| 6 tools | ~4,800 | 4.4-4.8 s | 2.5-3.0 s |

**Where the time went** (llama-server timings, all requests of the 30 runs; the Mac's one smoke-test run and one
6-tool trial run before the real runs are left out):

| | Reading (prefill) | tokens read | reading speed | Writing (decode) | tokens written | writing speed |
|---|---|---|---|---|---|---|
| Mac mini, all tools | 9.8 min | 533,126 | 909 tok/s | 17.9 min | 59,684 | 55.5 tok/s |
| DGX Spark, all tools | 5.6 min | 576,493 | 1,719 tok/s | 18.8 min | 57,989 | 51.5 tok/s |
| Mac mini, 6 tools | 5.2 min | 275,989 | 878 tok/s | 25.9 min | 87,897 | 56.6 tok/s |
| DGX Spark, 6 tools | 4.9 min | 320,329 | 1,091 tok/s | 50.3 min | 154,197 | 51.1 tok/s |

So: the Mac writes about 8% faster but reads about half as fast. With all tools both write for about the same time
(~18-19 min), and the Mac's extra ~4 min of reading is the whole gap (0.96 vs 0.83 min/task).

**6 tools didn't help.** Reading time halved on the Mac (9.8 → 5.2 min) and the first request read in under 5 s, but
the model took more steps (14.4 → 19.3) and wrote more (+47%), so the Mac finished no sooner (1.02 min/task). On the
Spark it was worse: two runs looped, calling the same Bash check again and again:
- t08_csv trial 3: 341 steps, 12.0 min (332 Bash calls), passed in the end.
- t07_codes trial 2: 246 steps, 14.2 min (238 Bash calls, no edit at all), **failed** the hidden test.
Without those two runs the Spark's 6-tool average is still 1.44 min/task, slower than with all tools (0.83).
With 20 tools the model never looped (max 37 steps on the Mac, 21 on the Spark).

**The recorded race** (`termrec/record22.sh`, `rec/` not in the repo): t07_codes typed into both machines at the same
moment, all tools; both passed the hidden test (4 passed).

**Limits:** 10 small tasks in one 80-line project, 3 trials; one model, one quant, one runtime. The loops happened in
2 of 60 six-tool runs: enough to show the risk, not to give a rate. Claude Code prints a "cost" for local runs by
pricing local tokens as Claude's; ignore it.
