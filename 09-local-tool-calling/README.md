# 09 · Local LLM tool calling: how small can your model be?

Video: *Local LLM Tool Calling: How Small Can Your Model Be?* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

A tool call is just text: the tool's description is pasted into the prompt, the model writes a small piece of JSON
between two tags, and vLLM's parser turns it into the `tool_calls` your code runs. This folder measures how well four
sizes of Qwen3 (0.6B, 1.7B, 4B, 8B) do that: on single calls from the Berkeley Function Calling Leaderboard, and on a
small agent job where each call's result feeds the next.

| File | What it does |
|---|---|
| `serve.sh <model>` | Serves one model with vLLM (Docker) on localhost:8109, tool-call parser `hermes`, reasoning parser `qwen3`. |
| `ask.py <url> "<question>"` | One question, one tool, three views: the text the model reads, the text it writes, what your code gets. |
| `score.py <url> <model> <set>` | BFCL v3 `simple` (400), `multiple` (200) or `irrelevance` (240), scored BFCL-style: one call, right function, accepted values, nothing invented. Prints each miss and the score ± its standard error. |
| `agent.py <url> <model>` | 100 order-support questions that need 2, 3, 4 or 6 tool calls in a row (4 real tools, test data from a fixed seed). `THINK=1` turns thinking on. `python3 agent.py check` verifies every answer through the tools. |

```sh
# BFCL v3 data (Apache-2.0)
mkdir -p data/possible_answer
H=https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/resolve/main
for s in simple multiple irrelevance; do curl -sL $H/BFCL_v3_$s.json -o data/BFCL_v3_$s.json; done
for s in simple multiple; do curl -sL $H/possible_answer/BFCL_v3_$s.json -o data/possible_answer/BFCL_v3_$s.json; done

sh serve.sh Qwen/Qwen3-0.6B
python3 ask.py http://localhost:8109 "Find the area of a triangle with base 10 and height 5."
for s in simple multiple irrelevance; do python3 score.py http://localhost:8109/v1 lab $s; done
python3 agent.py http://localhost:8109/v1 lab
THINK=1 python3 agent.py http://localhost:8109/v1 lab
```

## Measured on my DGX Spark (2026-12-08)

vLLM v0.29.0, BF16, temperature 0, thinking off unless stated.

| Model | one tool (400) | pick from several (200) | no tool fits (240) | agent, thinking off (100) | agent, thinking on (100) |
|---|---|---|---|---|---|
| Qwen3-0.6B | 81.5% | 74.5% | 88.8% | 0 | 14 |
| Qwen3-1.7B | 91.2% | 89.5% | 87.1% | 0 | 35 |
| Qwen3-4B | 93.2% | 90.0% | 87.9% | 45 | 84 |
| Qwen3-8B | 95.2% | 93.5% | 85.4% | 66 | 95 |

8B on six-call chains: 24% with thinking off, 88% with it on. A second run differed by 1-2 questions per set: treat
gaps under ~2 points as a tie. These scores use a BFCL-style check, not BFCL's own harness, so they are not comparable
with the leaderboard.

## Links

- Berkeley Function Calling Leaderboard: https://gorilla.cs.berkeley.edu/leaderboard.html
- vLLM tool calling: https://docs.vllm.ai/en/latest/features/tool_calling.html
- Qwen3 function calling: https://qwen.readthedocs.io/en/latest/framework/function_call.html
