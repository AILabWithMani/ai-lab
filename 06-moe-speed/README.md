# 06 · Why a 30B model runs faster than an 8B one

Video: *Why a 30B Model Runs Faster Than an 8B One* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

Qwen3-30B-A3B is a mixture of experts: each of its 48 layers has 128 small feed-forward experts, and a router picks
8 of them for each token. So it reads only about 3 B of its 30.5 B weights per token, and by the division from
`03-prefill-decode` (memory bandwidth ÷ bytes read per token) it writes faster than the dense Qwen3-8B, which reads
all of its weights for every token. With many users at once, each token wakes its own experts and the advantage goes.

| File | What it does |
|---|---|
| `predict.py` | Weights read per token for both models, from their config.json shapes, and the speed limit 273 GB/s ÷ that. |
| `serve.sh dense\|moe` | Serves Qwen3-8B or Qwen3-30B-A3B with vLLM (Docker) on port 8106, same settings, prints the weights' memory. |
| `speed.py` | One user, 512 tokens, 3 runs: decode tokens/s after the first token. Standard library only. |
| `users.py` | 1, 4, 16 and 64 users at once, 256 tokens each: total and per-user tokens/s. Standard library only. |

```sh
python3 predict.py      # change BANDWIDTH to your GPU's memory bandwidth
sh serve.sh moe         # the 30B needs ~57 GiB for its BF16 weights; set --gpu-memory-utilization for your GPU
python3 speed.py
python3 users.py
```

## Measured on my DGX Spark (2026-12-03)

My NVIDIA DGX Spark (GB10, 128 GB unified memory, 273 GB/s NVIDIA spec), vLLM v0.29.0
(`vllm/vllm-openai:v0.29.0-aarch64`), BF16, `--gpu-memory-utilization 0.55 --max-model-len 8192 --max-num-seqs 64`.

| | [Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) (dense) | [Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B) (MoE) |
|---|---|---|
| Weights read per token (`predict.py`) | 7.57 B = 15.1 GB | 3.04 B = 6.1 GB |
| Speed limit 273 ÷ GB | 18.0 tok/s | 44.9 tok/s |
| Weights in memory (vLLM) | 15.27 GiB | 56.88 GiB |
| KV cache room | 350,000 tokens | 99,424 tokens |
| Decode, 1 user (`speed.py`) | 13.1 tok/s (73% of limit) | 29.8 tok/s (66%) |
| 4 users, total | 55.7 tok/s | **72.8** tok/s |
| 16 users, total | **217.5** tok/s | 196.6 tok/s |
| 64 users, total (per user) | **756.9** tok/s (11.8) | 557.0 tok/s (8.7) |

- A batch of n tokens wakes about 128 × (1 − (1 − 8/128)ⁿ) experts per layer if the router spread tokens evenly:
  ~29 at 4, ~82 at 16, ~126 at 64. So a big batch reads nearly all of the MoE's weights again each step.
- One machine, default settings. Large deployments spread experts over many GPUs (expert parallelism).

## Learn more
- [Qwen3 Technical Report](https://arxiv.org/abs/2505.09388) · [vLLM](https://github.com/vllm-project/vllm)
