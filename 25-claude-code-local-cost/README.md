# AI Lab #25: is local AI coding cheaper than Claude?

Video: Local AI Coding on Your Own Hardware, part 5 (the last). What one coding task costs in electricity on a DGX
Spark (GPU power) and a Mac mini (whole machine), against Claude Opus 5.5's own cost on the same tasks, plus the
machine's price spread over 3 years. Numbers and formulas: `results.md`.

- `power25.py`: energy per part-4 arm from Prometheus (run on the Spark next to `../23-claude-code-quants/runs`).
- `power/solo_run.json`: the trace shown in the video (Qwen4 Q4 alone on the easy task, 1 s nvidia-smi samples).
  Raw CSVs: `../24-claude-code-best-model/power/`.
- Claude's cost per task: `cost_usd` in `../23-claude-code-quants/runs/claude/*/result.json` ($14.20 for 30 runs).

`mac/`: the Mac mini run. `mac25.sh` serves Qwen4 Q4, logs 120 s idle, then one scored run of t05_trace with macmon
every 1 s (`power/*.jsonl`, `sys_power` = whole machine, `all_power` = chip); `runs/q4p/` is the scored run
(transcript left out). Totals in `results.md`.
