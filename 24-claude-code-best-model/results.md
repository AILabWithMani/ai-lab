# #24 results: best local coding model for Claude Code, 64 GB vs 128 GB

Measured on my DGX Spark, 2026-12-28. Raw data on the Spark in `~/ai-lab-demo/23/`: `score24.txt` (`run.py score`),
`runs/<arm>/<task>-<trial>/result.json`, `m24.log`, `solo24.log`, `power/*.csv`, recordings `rec/t05_trace-<arm>.mp4`.

## Setup (same for all four)

- Claude Code 2.1.302, same clean settings and tool list as part 3; `ANTHROPIC_BASE_URL` → llama-server on :8092.
- llama.cpp `~/ai-lab-demo/11/llama.cpp` (same build as part 3), `-ngl 999 -fa on --jinja -c 196608 -np 3` =
  65,536 tokens per slot, 3 runs at once; `CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536` (`serve24.sh`).
- Each model's recommended sampling: Qwen4 `--reasoning-budget 0 --temp 0.7 --top-p 0.8 --top-k 20 --presence-penalty 1.5`
  (as parts 1-3); Qwen3-Coder-Next `--temp 1.0 --top-p 0.95 --top-k 40` (model card); gpt-oss-120b `--temp 1.0 --top-p 1.0`
  (model card), reasoning at its default.
- 6 TinyDB tasks from part 3 (t01 hooks, t03 atomic bug, t05 misleading trace, t06 speed fix, t09 CLI tool, t10 index),
  2 tries each, 30-minute limit per run (`run.py LIMIT_S`), hidden test decides. A run over the limit is a fail.

| Arm | File | Size |
|---|---|---|
| Qwen4 Q4 (`q4p`) | Qwen4-35B-A3B UD-Q4_K_XL | 36.2 GB |
| Coder-Next Q4 (`cnq4`) | Qwen3-Coder-Next UD-Q4_K_XL | 49.6 GB |
| gpt-oss-120b (`oss120`) | gpt-oss-120b MXFP4 | 60.0 GB |
| Coder-Next Q8 (`cnq8`) | Qwen3-Coder-Next Q8_0 | 84.8 GB |

## Passed (of 2 per task)

| Task | Qwen4 Q4 | Coder-Next Q4 | gpt-oss-120b | Coder-Next Q8 | Claude (part 3, of 3) |
|---|---|---|---|---|---|
| t01 hooks | 2 | 0 | 0 | 0 | 3 |
| t03 atomic bug | 1 | 0 | 1 | 0 | 3 |
| t05 misleading trace | 2 | 2 | 2 | 2 | 3 |
| t06 speed fix | 0 | 0 | 0 | 0 | 3 |
| t09 CLI tool | 1 | 0 | 1 | 1 | 3 |
| t10 index | 0 | 0 | 0 | 0 | 3 |
| **All** | **6/12** | **2/12** | **4/12** | **3/12** | 18/18 |
| Minutes per task (all runs) | 19.0 | 14.9 | 18.7 | 13.0 | |
| Said done, hidden test failed | 1 of 6 fails | 6 of 10 | 7 of 8 | 6 of 9 | 0 |

For reference only (different rules: 3 tries, part 3): Qwen4 Q4 passed 12 of 18 on these same 6 tasks.

## Solo runs (t05, each model alone on the Spark, screen-recorded, GPU power logged)

`solo24.sh t05_trace`: 120 s idle, then the recorded run, nvidia-smi `power.draw` every second. Three passed the
hidden test (5 passed, [100%] at the end of each recording). **Coder-Next Q8 failed it**: it printed "All 263 tests
pass. The fix is complete.", then the hidden test failed 2 checks (test_mixed_batch, test_document_at_next_id_then_dict_both_survive).

| Model | Agent time | GPU avg during run | GPU energy (run) | Idle |
|---|---|---|---|---|
| Coder-Next Q4 | 140 s (2.3 min) | 33.4 W | 1.69 Wh | 10.8 W |
| Coder-Next Q8 (**failed**) | 169 s (2.8 min) | 31.1 W | 1.81 Wh | 10.6 W |
| Qwen4 Q4 | 233 s (3.9 min) | 31.2 W | 2.37 Wh | 10.7 W |
| gpt-oss-120b | 379 s (6.3 min) | 40.0 W | 4.68 Wh | 10.7 W |

Energy = mean watts × logged seconds / 3600 over the whole run CSV (includes typing and the hidden test, so slightly
more than agent time). GPU only: nvidia-smi doesn't see the CPU or the rest of the box.
