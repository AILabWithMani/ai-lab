# Results: Claude Code on 10 coding tasks, local model vs Claude (DGX Spark, 2026-12-22/23)

Claude Code 2.1.302, `claude -p <task> --dangerously-skip-permissions`, clean settings (`CLAUDE_CONFIG_DIR`), 3 trials
per task, each from a fresh copy of `shop/`. Pass = the task's hidden test in `hidden/` passes afterwards (the model
never sees it). Local: Qwen4-35B-A3B, Unsloth UD-Q4_K_XL GGUF (36 GB), llama.cpp `llama-server` ade3100 on the Spark,
64K context, one slot (`serve.sh`). Claude: the normal sign-in, model claude-opus-5-5.

| | Passed | Minutes per task (avg) | All 10 tasks | Steps (turns) per task | Tokens written per task |
|---|---|---|---|---|---|
| Qwen4-35B-A3B, thinking on (`serve.sh`) | **29/30** | 3.2 | 32 min | 14.5 | 9,333 |
| Qwen4-35B-A3B, thinking off (`serve.sh nothink`, `--reasoning-budget 0`) | **30/30** | 0.8 | 8.3 min | 13.9 | 1,929 |
| Claude Opus 5.5 | **30/30** | 0.3 | 3.3 min | 5.1 | 1,722 |

Per task (min/task, passed): see `python3 run.py score`. Slowest with thinking on: t07_codes 9.6 min (6.6, 8.9, 13.4),
t10_receipt 8.9 min; with thinking off the slowest is 1.3 min.

**The one failure** (thinking on, t10_receipt trial 2, 15.8 min): two steps of thinking (~55,000 and ~90,000
characters) checking the receipt format, then Claude Code's next request was 65,753 tokens and llama-server refused it:
`API Error: 400 request (65753 tokens) exceeds the available context size (65536 tokens)`. No code was written.

**What Claude Code sends before you type** (capture run through `tap.py`, `requests/001.json`): a system prompt
(5,833 characters) + 20 tool definitions (48,860 characters of JSON schema) + your task = **15,919 tokens** on
Qwen4's tokenizer. The Spark read it in **8.2 s** (1,946 tokens/s). Every later request resends all of it; llama.cpp
reuses what it has already read, so most steps read only a few hundred new tokens. Some steps (35 of 344 with thinking on,
31 with thinking off) re-read 4,000+ tokens.
Claude's first request for the same task: 10,055 tokens written to Anthropic's prompt cache (Claude's tokenizer).

**Where the local time went** (llama-server timings, all requests):

| | Reading (prefill) | Writing (decode) | Decode speed |
|---|---|---|---|
| thinking on | 5.7 min | 89.6 min | 52 tokens/s |
| thinking off | 5.6 min | 18.8 min | 52 tokens/s |

Longest single step (thinking on): 28,486 tokens written, 9.4 min. (Capture-run requests excluded.)

**Cost:** Claude Code's own estimate for the Claude run: $2.74 for 30 tasks at API prices (about 9 cents a task).
The local runs have no per-token bill. Claude Code still prints a "cost" for them ($13.32 and $7.09) by pricing the
local tokens as if they were Claude's: ignore it.

Limits: 10 small tasks in one 80-line Python project, 3 trials each; one quant, one runtime, one context size. On
bigger tasks the result can differ; harder benchmarks (DeepSWE, as on the OpenEvals Local LLM Leaderboard) are the
next step.
