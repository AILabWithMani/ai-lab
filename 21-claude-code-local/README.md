# 21 · Claude Code with a Local Model

Video: [*Claude Code with a Local Model: Does It Actually Work? (DGX Spark)*](https://youtu.be/sF90MguJuks) on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).
Series: Local AI Coding on Your Own Hardware, part 1.

Claude Code speaks Anthropic's Messages API, and so do llama.cpp's `llama-server` and Ollama (0.14+). So you can point
Claude Code at a model on your own machine with environment variables, no proxy:

```sh
./serve.sh                                        # Qwen4-35B-A3B in llama-server on 127.0.0.1:8092 (./serve.sh nothink: thinking off)
export ANTHROPIC_BASE_URL=http://127.0.0.1:8092
export ANTHROPIC_AUTH_TOKEN=local                 # any word, the server ignores it
export ANTHROPIC_API_KEY=""                       # empty: no Anthropic sign-in
export CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536       # the server's real context (-c); see "The one failure" in results.md
claude --model qwen4-35b-a3b
```

Without the last line, Claude Code assumes an unknown model has 200K tokens of context, never compacts in time, and a
long run ends with `request (65753 tokens) exceeds the available context size (65536 tokens)`.

Thinking off: use llama.cpp's `--reasoning-budget 0`. `--chat-template-kwargs '{"enable_thinking":false}'` fails with
Claude Code ("Conflicting thinking settings ... reasoning_effort=high"), because Claude Code asks for high effort on
every request.

## The test

`shop/` is a tiny Python shop (prices, cart, stock, CLI). `tasks.json` holds 10 everyday tasks (fix a total, make a
failing test pass, add a CLI option, rename across files, fix a crash from a stack trace, add discount codes, match a
receipt format, ...). Each has a hidden test in `hidden/` the model never sees; only a pass counts.

```sh
python3 run.py one local t07_codes 1      # arm: local | nothink | claude; each run starts from a fresh copy of shop/
python3 run.py all nothink 3              # every task, 3 trials
python3 run.py score                      # the scoreboard over runs/
python3 tap.py                            # optional: a pass-through recorder on :8093 that saves each request body
```

`run.py` gives each arm a clean `CLAUDE_CONFIG_DIR` (no plugins, MCP or CLAUDE.md). The `claude` arm needs a normal
Claude Code sign-in.

**Safety:** runs use `--dangerously-skip-permissions`, and the hidden tests run model-written code, both with your
user's permissions and environment. Run them in a throwaway VM or container with nothing secret in it. The `claude`
arm links your Claude Code sign-in into `cc-home-claude/` (git-ignored here): never commit that folder. `termrec/` holds the scripts that screen-recorded the runs shown in the video.

## Results (DGX Spark, 2026-12-22/23, 3 trials × 10 tasks)

| | Passed | Min per task | Steps per task | Tokens written per task |
|---|---|---|---|---|
| Qwen4-35B-A3B, thinking on | 29/30 | 3.2 | 14.5 | 9,333 |
| Qwen4-35B-A3B, thinking off | 30/30 | 0.8 | 13.9 | 1,929 |
| Claude Opus 5.5 | 30/30 | 0.3 | 5.1 | 1,722 |

Before you type, Claude Code sends 15,919 tokens (system prompt + 20 tool definitions + your task); the Spark read
it in 8.2 s. But the time went into writing (thinking), not re-reading. Details, limits and the one failure:
[`results.md`](results.md). Raw runs: `runs/`.
