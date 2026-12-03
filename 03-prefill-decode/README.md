# 03 · How fast will your local LLM run?

Video: *How Fast Will Your Local LLM Run? One Division Tells You* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

An LLM answers in two phases. **Prefill** reads the whole prompt at once and is limited by compute. **Decode** writes
one token at a time, and every token reads all the weights from memory, so it is limited by memory bandwidth:

    max decode tokens/s ≈ memory bandwidth (GB/s) ÷ model size (GB)

| File | What it does |
|---|---|
| `predict.py` | Model file (or size in GB) + your bandwidth → the decode ceiling. Without `--bw` it shows common machines. Standard library only. |
| `run.sh` | Builds llama.cpp (CPU, or `cuda`), downloads Qwen3-8B Q4_K_M and Q8_0, runs `llama-bench` and `llama-batched-bench`. |

```sh
python3 predict.py                                   # self-check + common machines
python3 predict.py models/Qwen3-8B-Q4_K_M.gguf --bw 89.6
sh run.sh            # CPU only, any machine
sh run.sh cuda       # NVIDIA GPU
```

In `llama-bench`, `pp512` is prefill (a 512-token prompt) and `tg128` is decode (128 generated tokens), in tokens/s.
On a CPU, set `-t` to your number of fast (performance) cores: more threads can be slower.

## Measured on my DGX Spark (2026-11-27)

My NVIDIA DGX Spark (GB10, 128 GB LPDDR5x unified memory, 273 GB/s NVIDIA spec), Ubuntu 24.04.4, driver
580.159.03, CUDA 13.0, llama.cpp build 8e23278. Models: [Qwen/Qwen3-8B-GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF).

| Model | Size | Where | Prefill pp512 | Decode tg128 | Ceiling (273 ÷ size) |
|---|---|---|---|---|---|
| Q4_K_M | 5.03 GB | GPU | 3,530.11 ± 19.85 | 42.73 ± 0.11 | 54.3 (79%) |
| Q8_0 | 8.71 GB | GPU | 3,115.85 ± 19.98 | 28.18 ± 0.02 | 31.3 (90%) |
| Q4_K_M | 5.03 GB | CPU only, 10 threads | 37.75 ± 0.37 | 20.19 ± 0.16 | |
| Q8_0 | 8.71 GB | CPU only, 10 threads | 78.61 ± 0.18 | 12.86 ± 0.04 | |

GPU vs CPU: 94× faster at prefill, 2.1× at decode. The CPU shares the same memory but pulls about 100-112 GB/s of it.

`llama-batched-bench`, Q4_K_M on the GPU, each user 512 prompt + 128 generated tokens:

| Users | Decode, all users (S_TG t/s) | Per user | Decode time (T_TG s) |
|---|---|---|---|
| 1 | 41.82 | 41.8 | 3.061 |
| 4 | 164.23 | 41.1 | 3.118 |
| 16 | 480.04 | 30.0 | 4.266 |
| 32 | 678.47 | 21.2 | 6.037 |

## Learn more
- [llama.cpp](https://github.com/ggml-org/llama.cpp) · [llama-bench README](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md)
- Splitwise (Patel et al., ISCA 2024): [arxiv.org/abs/2311.18677](https://arxiv.org/abs/2311.18677)
- Roofline (Williams, Waterman, Patterson, CACM 2009): [doi.org/10.1145/1498765.1498785](https://doi.org/10.1145/1498765.1498785)
- Speculative decoding (Leviathan et al., ICML 2023): [arxiv.org/abs/2211.17192](https://arxiv.org/abs/2211.17192)
- TTFT / TPOT definitions: [vLLM docs](https://docs.vllm.ai/en/latest/benchmarking/cli/)
