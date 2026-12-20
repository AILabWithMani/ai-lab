# 19 · Context Engineering Explained

Video: [*Context Engineering Explained: What's Really Inside Your AI's Context Window*](https://youtu.be/F77GFGD85iM) on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

What fills an AI agent's context window before you type anything, how answers get worse as the window fills
(context rot), and four ways to keep it small: select, isolate, compress, write. Everything ran on my DGX Spark with
one small open model, Qwen3-8B (Q4_K_M) in [llama.cpp](https://github.com/ggml-org/llama.cpp) (build ade3100),
greedy, thinking off.

| File | What it does |
|---|---|
| `serve.sh` | Starts `llama-server` on 127.0.0.1:8091 with a 40,960-token window. Expects `bin/` (llama.cpp build) and `models/Qwen3-8B-Q4_K_M.gguf`. |
| `mcp_tools.py` | Asks four public MCP servers for their tool list (`tools/list` only, no tool ever runs) and saves the definitions to `tools/<name>.json`. Each server runs once, pinned, in a throwaway container: no mounts, no secrets, dropped capabilities. |
| `count.py` | Counts each part of the agent's context in tokens, through the model's own chat template and tokenizer. `count.py tools` counts each MCP server on its own. |
| `rot.py [trials]` | Context rot: one fact (lookup) or two facts to join (hop) hidden among look-alike notes, at ~1K to ~32K tokens and at 10%, 50% and 90% of the way in. Writes `results.csv`. |
| `docs.py` | Makes the made-up company docs the agent searches (`docs/services`, `teams`, `incidents`). Seeded, so you get the same files. |
| `agent.py SETUP [n]` | A small agent answers the 40 questions in `questions.json` under one setup; appends to `runs.csv`. |
| `summ.py` | Sums `runs.csv` per setup and saves the recorded rows to `runs-recorded.csv`. |

```sh
./serve.sh &
python3 mcp_tools.py && python3 count.py && python3 count.py tools
python3 rot.py 30
python3 docs.py
for s in baseline select isolate session session-compress session-write; do python3 agent.py $s; done
python3 summ.py
```

MCP servers: `@modelcontextprotocol/server-filesystem` 2.5.0, `server-memory` 2.2.4, `@playwright/mcp` 0.0.88,
`github-mcp-server` v2.4.1.

## Measured on my DGX Spark (2026-12-19, recorded runs)

**What fills the window** (each part = how much the prompt grows when it is added):

| Part | Tokens |
|---|---|
| system prompt | 119 |
| rules file (AGENTS.md) | 85 |
| the agent's own 3 tools | 292 |
| MCP filesystem (18 tools) | 4,094 |
| MCP memory (9 tools) | 2,232 |
| MCP playwright (25 tools) | 5,090 |
| MCP github (47 tools) | 14,232 |
| **before the question** | **26,144 (63.8% of 40,960)** |
| the question | 24 |
| two files the agent read | 2,053 + 114 |
| **total** | **28,335 (69%)** |

**Context rot** (correct out of 90 = 30 trials × 3 positions):

| Context | Lookup | Hop (two facts) |
|---|---|---|
| ~1K | 89 | 90 |
| ~4K | 89 | 82 |
| ~8K | 87 | 59 |
| ~16K | 81 | 40 |
| ~32K | 53 | 27 |

At ~32K the hop question by position was 13 / 4 / 10: worst when the facts sit in the middle.

**The agent, 40 questions:**

| Scenario | Setup | Correct | Tokens read | Peak context |
|---|---|---|---|---|
| A: tool bloat | baseline (99 MCP tools + 3 own) | 26 | 3,670,833 | 30,523 |
| A | select (own 3 tools only) | **31** | **140,426** | 4,827 |
| A | isolate (sub-agent reads the files) | 30 | 2,507,201 | 26,186 |
| B: one long session | full history | 29 (window full from q34, 7 lost) | 2,524,366 | 40,212 |
| B | compress (summary of earlier Q→A) | 25 | 210,676 | 4,070 |
| B | write (notes file) | **30** | **194,154** | 2,680 |

- Select read 26× fewer tokens than baseline and got more right.
- Compress lost answers because the agent became sure of itself: 3 incident questions were answered with one model call, no file opened, and an invented cause.
- An earlier dry run gave the same correct counts.
