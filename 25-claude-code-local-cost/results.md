# #25 results: what a local coding task costs in power

Measured on my DGX Spark and Mac mini, 2026-12-28. Raw data: Spark `~/ai-lab-demo/23/` (power/*.csv, runs/, Prometheus
`spark_gpu_power_watts`, 5 s, 90-day retention); Mac `~/ai-lab-demo/25/` (macmon JSON, results/).

## Spark, one task alone (solo24.sh, nvidia-smi power.draw every 1 s; GPU only)

| | Qwen4 Q4, t05 (passed) |
|---|---|
| Idle before the run (120 s) | 10.7 W |
| During the run (274 s logged) | 31.2 W average, 55.7 W peak |
| Energy, the run | 2.37 Wh |
| Trace on screen | `assets/power/solo_run.json` (last 60 s of idle + the run, 1 s samples) |

Derived, labelled on screen: an average part-3 task took 12.64 min (Qwen4 Q4, 30 runs) → 31.2 W × 12.64 min = **6.6 Wh**
→ × 18.64¢/kWh = **0.12¢ per task**; ÷ 0.6 pass rate (18/30) = **0.2¢ per passed task**. Claude: $14.20 / 30 = 47¢.

## Spark, three at once (part 4 arms, Prometheus avg over each arm's window; vllm-qwen38 stopped)

| Model | Runs | Passed | Window | GPU avg | Energy | Wh per run | Wh per passed task |
|---|---|---|---|---|---|---|---|
| Qwen4 Q4 | 12 | 6 | 80.8 min | 35.9 W | 48.3 Wh | 4.0 | 8.1 |
| Coder-Next Q8 | 12 | 3 | 56.8 min | 36.5 W | 34.6 Wh | 2.9 | 11.5 |
| gpt-oss-120b | 12 | 4 | 86.9 min | 39.0 W | 56.5 Wh | 4.7 | 14.1 |
| Coder-Next Q4 | 12 | 2 | 62.6 min | 39.8 W | 41.6 Wh | 3.5 | 20.8 |

Window = first run start to last run end; includes idle moments between runs (real cost).

## Mac mini M5 Pro 64 GB, one task alone (mac25.sh, macmon 1 s)

Qwen4 Q4, t05: passed in 3.8 min (230 s). Idle: system 3.6 W. Run: system 61.7 W average (max 79.9), chip 47.1 W.
Energy: **3.94 Wh whole machine**, 3.01 Wh chip.

## Break-even (derived, scenes.py)

Machine over 3 years: Spark $6,950 → $6.35/day; Mac mini $2,899 → $2.65/day. Against 47¢ per task at a 0.6 pass rate:
Spark 22.6 tasks/day, Mac mini 9.4. One at a time at 12.64 min/task: 38 tasks in 8 hours.
