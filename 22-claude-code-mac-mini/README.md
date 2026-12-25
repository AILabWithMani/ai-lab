# 22 · Claude Code on a Mac mini vs DGX Spark: same local model, 10 real tasks

Video: [*Claude Code on a Mac mini vs DGX Spark: Same Local Model, 10 Real Tasks*](https://youtu.be/l8w3CC2mBdg) (Local AI Coding series, part 2;
part 1 is [21-claude-code-local](../21-claude-code-local)).

The same Qwen4-35B-A3B GGUF, the same llama.cpp build and the same Claude Code version on a 64 GB Mac mini (M5 Pro)
and on the DGX Spark, on the 10 tasks with hidden tests from video 21. Then the same with only 6 tools.
Results: [results.md](results.md).

## Run it

1. Download the model (36 GB): `hf download unsloth/Qwen4-35B-A3B-GGUF --include "UD-Q4_K_XL/*" --local-dir models/Qwen4-35B-A3B-GGUF`
2. Start the server: `./serve-mac.sh` (Metal) or `./serve-spark.sh` (CUDA). Same flags: thinking off, 64K context.
   Edit the model and `llama-server` paths at the top.
3. Point Claude Code at it. `run.py` sets the first three for the benchmark; add the fourth for everyday use
   (the benchmark runs didn't set it, as in video 21):
   ```sh
   export ANTHROPIC_BASE_URL=http://127.0.0.1:8092
   export ANTHROPIC_AUTH_TOKEN=local
   export ANTHROPIC_API_KEY=""
   export CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536
   ```
4. `python3 run.py all nothink 3` (all tools) or `python3 run.py all lean 3` (6 tools), then `python3 run.py score`.
   `python3 split.py <server log>` sums reading vs writing time; `python3 agg.py nothink lean` gives the averages.

On a Mac without developer tools, install Apple's Command Line Tools first (`xcode-select --install`): the runs need
`git`. Python 3.12 + pytest for the hidden tests (`uv venv -p 3.12 .venv && uv pip install -p .venv pytest`).

**Safety:** runs use `--dangerously-skip-permissions`, and the hidden tests run model-written code, both with your
user's permissions. Run them in a throwaway VM or user account with nothing secret in it.
