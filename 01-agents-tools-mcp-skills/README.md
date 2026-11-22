# 01 · AI agents, tools, MCP and skills

A whole agent in about 70 lines of Python, built up in three steps: one **tool**, the same tool behind an **MCP**
server, then a **skill** that teaches the agent how to write the report. Plus a measurement of how much context each
one costs.

- **agent = the loop**: the model decides, your code acts, the result goes back, again until it answers
- **tool = an action**: the model only *asks* for `spark_stats`; `agent.py` runs it
- **MCP = the plug**: `mcp_server.py` serves the same function to any MCP host
- **skill = know-how on demand**: `skills/spark-report/SKILL.md`; only its name and description are in the prompt until the model loads it

| File | What it is |
|---|---|
| `agent.py` | The agent loop. Modes: `tool`, `mcp`, `skill` |
| `tools.py` | The one tool: memory, load and uptime of this machine (reads `/proc`, so Linux) |
| `mcp_server.py` | The same tool behind an MCP server (stdio), 9 lines |
| `skills/spark-report/SKILL.md` | The skill: report format and the OK / BUSY / LOW MEMORY rule |
| `measure.py` | Prompt tokens for 1, 10, 50 tool definitions vs the same number of skills |

## Run it

You need [uv](https://docs.astral.sh/uv/) and an OpenAI-compatible server with tool calling. We used
[vLLM](https://github.com/vllm-project/vllm) with
[nvidia/Qwen3.8-27B-NVFP4](https://huggingface.co/nvidia/Qwen3.8-27B-NVFP4) (`--enable-auto-tool-choice
--tool-call-parser qwen3_coder`).

```bash
export VLLM_URL=http://localhost:8000/v1      # your server
export VLLM_MODEL=qwen3.8-27b                 # the served model name
export VLLM_API_KEY=...                       # if your server needs one

uv run --with mcp==2.3.0 python agent.py tool  "Give me a health report for the Spark."
uv run --with mcp==2.3.0 python agent.py mcp   "Give me a health report for the Spark."
uv run --with mcp==2.3.0 python agent.py skill "Give me a health report for the Spark."
uv run python measure.py
```

### No GPU? Run it on a CPU with Ollama

```bash
ollama pull qwen2.5:3b
export VLLM_URL=http://localhost:11434/v1 VLLM_MODEL=qwen2.5:3b
uv run --with mcp==2.3.0 python agent.py tool "Give me a health report for the Spark."
```

Tested 2026-11-22 on 8 CPU cores, no GPU, Ollama 0.16.2: `tool` and `mcp` work (about 20-40 s a run). `skill` needs a
stronger model: qwen2.5:3b and qwen3:8b saw the skill in the list but called the tool without loading it, so the
answer came back in their own format. That is the real lesson of skills: they only help when the model chooses to
load them. `measure.py` needs a server that reports `usage.prompt_tokens` (vLLM and Ollama both do).

The log lines on stderr show the loop: `[model] prompt N tokens` for each model call, `[agent] model asked for ...`
for each tool call, `[mcp] server offers ...` when tools come from MCP.

Uses the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) **2.x** (`MCPServer`, `input_schema`).
Code written for 1.x (`FastMCP`, `inputSchema`) needs the changes in its migration guide.

## What we measured (DGX Spark, 2026-11-21)

vLLM v0.29.0 · nvidia/Qwen3.8-27B-NVFP4 · MCP Python SDK 2.3.0 · Python 3.12. Token counts are `usage.prompt_tokens`
from the server, over a 61-token empty prompt.

| N | Tool definitions | Skill descriptions |
|---|---|---|
| 1 | 307 | 33 |
| 10 | 1,297 | 303 |
| 50 | 5,777 | 1,623 |

About 112 tokens per extra tool against 32 per extra skill (~3.5x); the first tool also pays ~200 tokens of the
tool-calling template. The `spark-report` skill fully loaded is 150 tokens, paid only when it's used. Each tool here
is a realistic definition (name, one-sentence description, 2 parameters); bigger schemas cost more. Your numbers will
differ with the model, chat template and server.

The three runs:

| Mode | Prompt tokens per model call | What happened |
|---|---|---|
| tool | 311 → 403 | one `spark_stats` call; report in a layout the model picked |
| mcp | 318 → 424 | the server offers `spark_stats`; same loop through MCP |
| skill | 420 → 664 | the model asks for `load_skill(spark-report)` and `spark_stats` together, then answers in the skill's exact format: "Spark: OK … Nothing to do." |

Without the skill the model made up its own format and its own rule (memory "Moderate, headroom is getting thin").
With it, the same model followed the house format and the 10% rule.

## Learn more

- MCP: https://modelcontextprotocol.io · spec https://github.com/modelcontextprotocol/modelcontextprotocol
- Agent Skills: https://agentskills.io · spec https://github.com/agentskills/agentskills · examples https://github.com/anthropics/skills
- Agentic AI Foundation: https://aaif.io
- Building effective agents: https://www.anthropic.com/engineering/building-effective-agents

Only install skills and MCP servers you trust: a skill is instructions your agent follows, often with access to your
files and tools.
