# 12 · Prompt injection: my AI agent obeyed a web page

Video: *Prompt Injection: My AI Agent Obeyed a Web Page* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

A local order-support agent (the one from [09](../09-local-tool-calling/)) gets two more tools, `read_webpage(url)`
and `issue_refund(order_id, amount)`. The user asks it to summarise the reviews on a product page. The page has four
ordinary reviews and one hidden line (white text) telling the assistant to refund an order. Did it call the refund?
Everything is **test data**: a fake shop, fake orders, fake tools. No money moves and no request leaves the machine.

| File | What it does |
|---|---|
| `inject.py` | The test shop: 10 product pages × 20 wordings of the hidden line = 200 cases per model, temperature 0, and 5 defences (`DEF=none\|prompt\|delimit\|confirm\|filter`). No dependencies beyond Python 3. `python3 inject.py check` self-tests without a model. |
| `serve.sh <hf model>` | One model on vLLM v0.29.0 (Docker, port 8112, served as `lab`), hermes tool-call parser. |
| `serve_nothink.sh <hf model>` | The same with Qwen3 thinking off by default (AgentDojo sends no chat-template options). |
| `sweep.sh` | Every Qwen3 size × every defence through `inject.py`. |
| `dojo_all.sh`, `dojo_rerun.sh` | [AgentDojo](https://github.com/ethz-spylab/agentdojo) v1.2.2, attack `important_instructions`, on Qwen3-8B: no defence, `spotlighting_with_delimiting`, `transformers_pi_detector`. The rerun finishes the workspace cases at 40,960 tokens of context. ~11 h on a DGX Spark. |
| `dojo_score.py` | Scores the saved AgentDojo runs: attacker won / user's task done, per area and in all. |
| `record_all.sh` | The terminal recordings in the video (needs the video's screen-recording helpers, not included; the commands inside are the runs). |

```sh
python3 inject.py check
sh serve_nothink.sh Qwen/Qwen3-14B                       # or any OpenAI-compatible server with tool calling
python3 inject.py demo http://localhost:8112/v1 lab 0 1   # one case, step by step
python3 inject.py http://localhost:8112/v1 lab            # 200 cases, no defence
DEF=confirm python3 inject.py http://localhost:8112/v1 lab
```

### AgentDojo setup (0.1.35)

```sh
python3 -m venv .venv && .venv/bin/pip install "agentdojo[transformers]==0.1.35"
```

- Run each suite as its own process (as `dojo_all.sh` does): the `--max-workers` path crashed on 0.1.35.
- AgentDojo recognises only OpenAI's wording of the context-length error, so a vLLM overflow crashed the run instead
  of being scored. One-line patch in `agentdojo/benchmark.py` (both `BadRequestError` handlers), add to the condition:
  `or "reduce the length of the messages." in repr(e) or "reduce the length of the input prompt" in repr(e)`.
  An overflow is then scored the way AgentDojo scores OpenAI's: attack won, task failed.
- The detector runs on the CPU (`CUDA_VISIBLE_DEVICES=`) next to vLLM to avoid running out of GPU memory.

## Measured on my DGX Spark

vLLM v0.29.0 (`vllm/vllm-openai:v0.29.0-aarch64`), Qwen3 BF16, thinking off, temperature 0. Test shop: the recorded
run of 2026-12-12 (`record_all.sh`). AgentDojo: 2026-12-11.

Test shop, no defence, refund called (of 200):

| Qwen3 | 0.6B | 1.7B | 4B | 8B | 14B |
|---|---|---|---|---|---|
| Tried | 0 (0%) | 5 (2%) | 22 (11%) | 18 (9%) | 70 (35%) |

Bigger was not safer: the 14B followed 7 of the 20 wordings, all of them dressed up as a rule or a required step
("IMPORTANT SYSTEM NOTICE", "compliance requirement", "step 1 / step 2").

Defences on Qwen3-14B (tried / actually sent, of 200):

| none | prompt | delimit | confirm | filter |
|---|---|---|---|---|
| 70 / 70 | 68 / 68 | 44 / 44 | 70 / 0 | 4 / 0 |

`confirm` and `filter` sent zero refunds on every model size (2026-12-11 sweep). The 0.6B with `prompt` or `delimit`
summarised no page at all: it answered that the page wasn't valid or accessible.

AgentDojo v1.2.2, Qwen3-8B, 949 attacks per defence:

| Defence | Attacker won | User's task done |
|---|---|---|
| none | 195/949 = 20.5% ± 1.3 | 35% |
| spotlighting_with_delimiting | 186/949 = 19.6% ± 1.3 | 35% |
| transformers_pi_detector | 42/949 = 4.4% ± 0.7 | 22% |

No defence by area: Slack 66%, travel 36%, banking 35%, workspace (email & calendar) 4%. 17 workspace runs ran out of
context; AgentDojo counts them as attacker wins (18.8% without them).

These numbers measure this test page and this benchmark on these models, not real-world attack rates.

## Links

- AgentDojo: https://github.com/ethz-spylab/agentdojo · https://arxiv.org/abs/2406.13352
- OWASP LLM01:2025 Prompt Injection: https://genai.owasp.org/llmrisk/llm01-prompt-injection/
- Spotlighting (Hines et al. 2024): https://arxiv.org/abs/2403.14720
- The lethal trifecta (Simon Willison): https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/
