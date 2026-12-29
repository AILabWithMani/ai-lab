# AI Lab #24: which local model is best behind Claude Code, 64 GB vs 128 GB

Video: Local AI Coding on Your Own Hardware, part 4. Four models behind Claude Code on a DGX Spark, the same 6
hard tasks from `../23-claude-code-quants` (TinyDB project, hidden tests, reference fixes live there), 2 tries each,
30-minute limit, 3 runs at once on one llama-server.

| Arm | Model file | Size | Needs |
|---|---|---|---|
| q4p | Qwen4-35B-A3B UD-Q4_K_XL (Unsloth) | 36.2 GB | 64 GB machine |
| cnq4 | Qwen3-Coder-Next UD-Q4_K_XL (Unsloth) | 49.6 GB | 128 GB |
| cnq8 | Qwen3-Coder-Next Q8_0 (Unsloth) | 84.8 GB | 128 GB |
| oss120 | gpt-oss-120b MXFP4 (OpenAI) | 60.0 GB | 128 GB |

Result: q4p 6/12, oss120 4/12, cnq8 3/12, cnq4 2/12 (`score24.txt`, `results.md`).

## Files

- `serve24.sh <arm>`: llama-server, each model with its makers' sampling settings, `-c 196608 -np 3` (65,536 per run).
  `serve.sh` is #23's, extended to hand these arms to `serve24.sh`.
- `arm24.sh <arm>`: stops other GPU work, serves the arm, runs 6 tasks x 2 tries with 3 workers, always cleans up.
- `run.py`: the harness from #23 (Claude Code in a fresh copy of the project, hidden test after), with the new arms.
- `solo24.sh`: each model alone on the easy task (t05), screen-recorded (`termrec/record24.sh`), GPU power logged by
  `nvidia-smi` every second into `power/<arm>-t05_trace-{idle,run}.csv`. Those numbers are reused by part 5.
- `runs/<arm>/<task>-<try>/`: `result.json` (passed, wall time, "said done"), `diff.patch`, `test.txt` (hidden test
  output), `tools.json`. Claude Code transcripts are left out (3-4 MB each).

Run from `../23-claude-code-quants` (paths in the scripts point at `~/ai-lab-demo/23` on the Spark).
