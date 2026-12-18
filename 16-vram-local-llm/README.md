# 16 · How much VRAM do you need for local LLMs?

Video: [*How Much VRAM Do You Need for Local LLMs?*](https://youtu.be/p8MXnxgB-JA) on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

The same llama.cpp command on my DGX Spark (GB10, 128 GB) and a Mac mini (M5 Pro, 64 GB), for Qwen3 0.6B to 32B,
gpt-oss-20b and 120b, and Llama 3.3 70B, at a short (4K) and a long (32K token) conversation. llama.cpp prints its own
memory breakdown: **model weights + context (KV cache, the conversation) + compute buffers**.

| File | What it does |
|---|---|
| `fit.sh <model> <ctx>` | Loads one GGUF fully on the GPU, asks one question, prints llama.cpp's memory line and speed. |
| `measure.sh` | Every model in `./models` × 4K and 32K → CSV (`model,ctx,total_mib,weights_mib,kv_mib,compute_mib,gen_tok_s`). |
| `check_formula.py` | Checks the rule from the video against the CSV: KV = 2 × layers × KV heads × head size × 2 bytes × tokens. |
| `configs.txt` | Each model's own `config.json` (layers, KV heads, head size) used by the formula. |
| `results-*-dryrun-2026-12-17.csv` | Spark and Mac runs. Memory is identical to the MiB on both machines. |

```sh
./fit.sh Qwen3-8B-Q4_K_M 32768
LLAMA=~/llama.cpp/build/bin MODELS=./models ./measure.sh > results.csv
python3 check_formula.py results.csv
```

## Measured (2026-12-17)

llama.cpp b13146 (ade3100), `llama-cli -ngl 99 -fa on -fit off -n 64`, 1 GB = 1,024 MiB. Speeds are from the
recorded takes in the video (Spark) and the dry run (Mac).

| Model | ctx | Total GB | Weights | KV | Spark tok/s | Mac tok/s |
|---|---|---|---|---|---|---|
| Qwen3-0.6B Q8_0 | 32K | 4.1 | 0.6 | 3.5 | 255 | 254 |
| Qwen3-4B Q4_K_M | 32K | 6.9 | 2.3 | 4.5 | 73 | 93 |
| Qwen3-8B Q4_K_M | 4K | 5.0 | 4.4 | 0.6 | 41.7 | 55 |
| Qwen3-8B Q4_K_M | 32K | 9.0 | 4.4 | 4.5 | 41.9 | 55 |
| Qwen3-8B Q8_0 | 4K | 8.2 | 7.5 | 0.6 | 27.7 | – |
| Qwen3-8B BF16 | 4K | 14.8 | 14.1 | 0.6 | 15.0 | – |
| gpt-oss-20b MXFP4 | 32K | 11.6 | 10.7 | 0.8 | 78.9 | 91 |
| Qwen3-14B Q4_K_M | 32K | 13.1 | 8.0 | 5.0 | 23.4 | 32 |
| Qwen3-30B-A3B Q4_K_M | 32K | 20.2 | 17.1 | 3.0 | 83.8 | 96 |
| Qwen3-32B Q4_K_M | 32K | 26.2 | 18.0 | 8.0 | 10.4 | 14 |
| Llama-3.3-70B Q4_K_M | 32K | 49.3 | 39.0 | 10.0 | 4.8 | 6.8 |
| gpt-oss-120b MXFP4 | 32K | 59.7 | 58.4 | 1.2 | 54.6 | **crash** (4K) |

The Mac mini loaded gpt-oss-120b, then crashed on the first token: `kIOGPUCommandBufferCallbackErrorOutOfMemory`.
macOS lets the GPU use 53,084 MiB (51.8 GB) of the 64 GB, and the model needs 58.7 GB.

`check_formula.py` matches llama.cpp to the MiB for every Qwen3 and Llama row. gpt-oss is 15 to 23 MiB above,
because for its sliding-window layers llama.cpp keeps the window plus one 512-token batch, padded to 768 tokens.

Models: [Qwen3](https://huggingface.co/Qwen), [gpt-oss](https://huggingface.co/openai), [Llama 3.3 GGUF (unsloth)](https://huggingface.co/unsloth). Runner: [llama.cpp](https://github.com/ggml-org/llama.cpp).
