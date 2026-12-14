# 13 · Ollama vs llama.cpp vs vLLM

Video: *Ollama vs llama.cpp vs vLLM: Which Should You Use?* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

One model (Qwen3 8B), three ways to run it, on my DGX Spark (and Ollama + llama.cpp on my Mac mini). Ollama runs
llama.cpp inside (its log shows `starting llama-server ... -c 40960 -np 1`), so for one user the two tie. With many
users at once, Ollama's defaults serve **one request at a time**; vLLM batches them.

| File | What it does |
|---|---|
| `bench.py URL MODEL one\|users\|long` | Works with all three (they speak the OpenAI API). `one`: one user, time to first token + tokens/s, 3 runs. `users`: 1, 4, 16, 32 requests at the same moment, total and per-user tokens/s. `long`: a ~19k-token prompt, time to first token. Standard library only. |
| `serve.sh ollama\|ollama32\|llama\|vllm\|vllm4` | Starts each server the way the video did. |
| `Modelfile` | Imports the GGUF into Ollama. |

```sh
mkdir models   # put Qwen3-8B-Q4_K_M.gguf here (Hugging Face: Qwen/Qwen3-8B-GGUF)
sh serve.sh llama
python3 bench.py http://localhost:8130 lab users
# your own Ollama: python3 bench.py http://localhost:11434 <model-name> users
```

## Measured (2026-12-13)

Qwen3-8B, greedy, `/no_think`, 256 new tokens. Ollama 0.32.15; llama.cpp b13146 (`-np 32 -kvu -c 65536`); vLLM 0.29.0
default settings. Ollama + llama.cpp: the same `Qwen3-8B-Q4_K_M.gguf`. vLLM: `Qwen/Qwen3-8B` (BF16) and
`nvidia/Qwen3-8B-NVFP4` (4-bit, a different format). Tokens per second; first token in ms.

**DGX Spark**

| Runtime | 1 user | first token | 4 users | 16 users | 32 users total (each) | 18,917-token prompt, first token |
|---|---|---|---|---|---|---|
| Ollama, defaults | 42.2 | 145 | 41.3 | 41.1 | 41.1 (1.3) | 8.5 s |
| Ollama, `OLLAMA_NUM_PARALLEL=32` only | fails: HTTP 500 (it starts `-c 1310720 -np 32`) | | | | | |
| Ollama, + `OLLAMA_CONTEXT_LENGTH=4096` | 42.4 | | 149.3 | 415.8 | 653.8 (20.4) | |
| llama.cpp | 43.5 | 136 | 172.7 | 533.2 | 772.6 (24.1) | 7.2 s |
| vLLM BF16 | 13.9 | 79 | 57.7 | 227.1 | 430.1 (13.4) | 5.9 s |
| vLLM NVFP4 | 38.6 | 132 | 152.4 | 595.3 | 1,089.0 (34.0) | 3.4 s |

Ready after: llama.cpp 9 s, vLLM BF16 257 s, vLLM NVFP4 181 s. vLLM reserves 92% of GPU memory by default
(`--gpu-memory-utilization 0.92`): KV cache room 675,440 tokens (BF16), 1,500,912 (NVFP4).

**Mac mini M5 Pro, 64 GB** (same GGUF)

| Runtime | 1 user | first token | 4 users | 16 users | 32 users total (each) |
|---|---|---|---|---|---|
| Ollama, defaults | 55.1 | 108 | 53.6 | 53.3 | 53.4 (1.7) |
| llama.cpp | 54.1 | 98 | 148.9 | 315.2 | 306.5 (9.6) |

vLLM on macOS runs on the CPU only and must be built from source (vLLM docs), so it wasn't run on the Mac.
