# 08 · Speculative decoding: can a tiny LLM make a big one faster?

Video: *Speculative Decoding: Can a Tiny LLM Make a Big One Faster?* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

For one user, a model writes one token per full read of its weights, and the GPU's compute mostly waits for memory.
Speculative decoding lets a tiny draft model guess a few tokens ahead; the big model checks them all in one read,
keeps the guesses up to the first wrong one, and adds one token of its own. This folder measures what that's worth,
per kind of prompt and with many users at once, and whether the answer stays the same.

| File | What it does |
|---|---|
| `serve.sh base\|draft\|ngram` | Serves Qwen3-8B with vLLM (Docker) on port 8108: alone, with Qwen3-0.6B guessing `K` (default 4) tokens, or with n-gram lookup. |
| `speed.py <name>` | One user, three prompts (story, code, maths), 512 tokens each after a full warm-up answer: tokens/s and the share of draft tokens accepted (vLLM `/metrics`). Saves the answers in `out/<name>/`. |
| `users.py` | 1, 4, 16 and 64 users asking at the same moment: total and per-user tokens/s. |
| `same.py <a> <b>` | Compares two runs' answers and shows where the text first differs. |

```sh
sh serve.sh base  && python3 speed.py base  && python3 users.py
sh serve.sh draft && python3 speed.py draft && python3 users.py
sh serve.sh ngram && python3 speed.py ngram && python3 users.py
sh serve.sh base  && python3 speed.py base2
python3 same.py base base2     # the model alone, twice
python3 same.py base draft     # alone vs with the tiny helper
```

Standard library only. Warm up before timing: the first long request after the server starts runs slow with
speculation (my first recording measured the story at 9.5 tokens/s instead of 23.0).

## Measured on my DGX Spark (2026-12-07)

My NVIDIA DGX Spark (GB10), vLLM v0.29.0 (`vllm/vllm-openai:v0.29.0-aarch64`), Qwen3-8B BF16,
`--gpu-memory-utilization 0.45 --max-model-len 8192 --max-num-seqs 64`, temperature 0, thinking off.

| One user, tokens/s | alone | + Qwen3-0.6B, 4 tokens | accepted | speedup | n-gram |
|---|---|---|---|---|---|
| story | 13.1 | 23.0 | 33% | 1.76× | 13.6 |
| code | 13.1 | 40.4 | 78% | **3.08×** | 16.2 |
| maths | 13.0 | 38.2 | 72% | 2.94× | 14.7 |

| Users at once | alone, per user | + draft, per user | speedup | n-gram, total vs alone total |
|---|---|---|---|---|
| 1 | 13.1 | 22.5 | 1.72× | 13.6 vs 13.1 |
| 4 | 13.9 | 20.3 | 1.46× | 54.8 vs 55.7 |
| 16 | 13.6 | 18.1 | 1.33× | 210.1 vs 217.6 |
| 64 | 11.8 | 12.3 | 1.04× | **710.7 vs 755.8 (−6%)** |

- Tokens per check = 1 + accepted ÷ checks: code 4.10, maths 3.89, story 2.33. The real speedup was 0.75× that in
  all three cases, so a guess-and-check round cost about 1.33 normal steps.
- Same answer: the model alone gave identical text twice for all three prompts. Alone vs with the draft: maths
  identical; the story differed after 138 characters, the code after 1,206. The papers and the vLLM docs promise the
  big model's output distribution "within hardware numerics", not identical characters.

## Sources

- Leviathan, Kalman, Matias, *Fast Inference from Transformers via Speculative Decoding* (ICML 2023): https://arxiv.org/abs/2211.17192
- Chen et al., *Accelerating Large Language Model Decoding with Speculative Sampling*: https://arxiv.org/abs/2302.01318
- vLLM speculative decoding: https://docs.vllm.ai/en/latest/features/speculative_decoding/
