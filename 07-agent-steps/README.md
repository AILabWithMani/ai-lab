# 07 · Why your AI agent gets slower with every step

Video: *Why Your AI Agent Gets Slower With Every Step* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

A model keeps nothing between calls, so every agent step resends the task, the tool definitions and the whole
history. The input grows at every step, the total grows much faster, and reading it (prefill) makes every step wait
longer. Prefix caching keeps the KV cache of text the server has already read, so a request that starts the same
only reads its new end. This folder measures all of that on a real agent.

| File | What it does |
|---|---|
| `serve.sh on\|off` | Serves Qwen3-30B-A3B with vLLM (Docker) on port 8107, prefix caching on or off, cached-token counts in the usage. |
| `lab.py` | What the others share: the server call, the task, two tools (`list_dir`, `read_file`, limited to the work folder). |
| `agent.py` | The agent. Prints per step: input tokens, how many were cached, time, action. Saves `steps.json`, `report.md`. |
| `replay.py` | Sends each saved step's exact input again, asking for 1 token: the time to the first token (prefill only). |
| `breaker.py` | The last step's input three ways: the same, with the last message changed, with a timestamp at the start. |
| `many.py 1 4 16` | 1, 4 and 16 agents on one server, each with its own first line: cache hit rate and time. |

```sh
git clone https://github.com/AILabWithMani/ai-lab work   # the agent's work folder (or set WORK=...)
sh serve.sh on            # the model needs ~57 GiB in BF16; set --gpu-memory-utilization for your GPU
python3 agent.py
python3 replay.py
python3 breaker.py
python3 many.py 1 4 16
sh serve.sh off && python3 replay.py    # the same replay without the cache
```

Standard library only. Any OpenAI-compatible server that reports `prompt_tokens_details.cached_tokens` works; change
`URL` in `lab.py`.

## Measured on my DGX Spark (2026-12-04)

My NVIDIA DGX Spark (GB10), vLLM v0.29.0 (`vllm/vllm-openai:v0.29.0-aarch64`), BF16, `--gpu-memory-utilization 0.55
--max-model-len 32768`, temperature 0, thinking off.

| | |
|---|---|
| Steps | 25 (24 tool calls, then the report) |
| Input at step 1 → step 25 | 285 → 13,136 tokens |
| Sent in total / read fresh | 172,083 / 13,379 tokens |
| First token, cache off (`replay.py`) | 549 ms at step 1 → 4,219 ms at step 25; 54.2 s in total |
| First token, cache on | 70-170 ms at every step; 2.8 s in total |
| Prefill rate (line fit) | ≈ 3,300 tokens/s |
| Same input again / last message changed / timestamp at start | 13,120 cached, 168 ms / 13,120, 185 ms / **208, 4,384 ms** |
| Cache hits with 1 / 4 / 16 agents | 92.3% (8.4 s) / 94.2% (20.9 s) / **26.0% (620.7 s)** |

- KV cache room at these settings: about 100,000 tokens. Sixteen 13 K-token histories don't fit, so the agents push
  each other's prefixes out and read them again.
- vLLM caches only full blocks, each keyed by its tokens and every token before it: one changed token near the start
  makes everything after it new.

## Learn more
- [vLLM prefix caching design](https://docs.vllm.ai/en/latest/design/prefix_caching.html)
- [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) ·
  [OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)
