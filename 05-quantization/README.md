# 05 · Why a 4-bit AI model is almost as smart

Video: *Why a 4-Bit AI Model Is Almost as Smart* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

The same model, Qwen3 8B, in three number formats: BF16 (16 bits per weight), FP8 (8 bits) and NVFP4 (NVIDIA's
4-bit format: 4-bit values with an FP8 scale for every block of 16, about 4.5 bits per weight). Fewer bits per weight
means less memory and faster writing, because decode reads every weight for every token (see `03-prefill-decode`).

| File | What it does |
|---|---|
| `serve.sh bf16\|fp8\|nvfp4` | Serves that checkpoint with vLLM (Docker) on port 8105 and prints the weights' memory. |
| `speed.py` | One user, 512 tokens, 3 runs: decode tokens/s after the first token. Standard library only. |
| `gsm8k.py` | All 1,319 GSM8K test questions, temperature 0, thinking off, graded. Standard library only. |

```sh
sh serve.sh nvfp4      # 4-bit x 4-bit maths needs Blackwell; vLLM falls back to 4-bit weights only (W4A16) on older GPUs
python3 speed.py
python3 gsm8k.py       # downloads the questions once to gsm8k_test.jsonl
```

## Measured on my DGX Spark (2026-12-01)

My NVIDIA DGX Spark (GB10, 128 GB LPDDR5x unified memory, 273 GB/s NVIDIA spec), driver 580.159.03, CUDA 13.0,
vLLM v0.29.0 (`vllm/vllm-openai:v0.29.0-aarch64`), `--gpu-memory-utilization 0.3 --max-model-len 8192 --max-num-seqs 64`.

| Checkpoint | Weights in memory | Decode, 1 user | Ceiling 273 GB/s ÷ weights | KV cache room | GSM8K (1,319) |
|---|---|---|---|---|---|
| [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) (BF16) | 15.27 GiB | 13.6 tok/s | 16.7 (82%) | 128,544 tokens | 1,240 = 94.0% |
| [Qwen/Qwen3-8B-FP8](https://huggingface.co/Qwen/Qwen3-8B-FP8) | 8.88 GiB | 22.7 tok/s | 28.6 (79%) | 160,288 tokens | 1,230 = 93.3% |
| [nvidia/Qwen3-8B-NVFP4](https://huggingface.co/nvidia/Qwen3-8B-NVFP4) | 5.98 GiB | 38.2 tok/s | 42.5 (90%) | 409,456 tokens (FP8 KV) | 1,216 = 92.2% |

- One standard error on 1,319 questions is about 0.7 points. The same BF16 model scored 1,239 when run 32 at a time
  and 1,240 at 64 at a time: batch size changes the order of the GPU's maths, so a few answers flip.
- NVFP4 is 2.55× smaller than BF16, not 4×: the input embeddings and the output layer (`lm_head`) stay in 16 bits,
  2 × 151,936 × 4,096 weights ≈ 2.3 GiB.

## Learn more
- NVIDIA, [Introducing NVFP4](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/)
- [vLLM quantization docs](https://docs.vllm.ai/en/latest/features/quantization/) · [vLLM](https://github.com/vllm-project/vllm)
- GSM8K, Cobbe et al. 2021: [arxiv.org/abs/2110.14168](https://arxiv.org/abs/2110.14168)
