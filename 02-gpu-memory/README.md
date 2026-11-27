# 02 · Why your GPU runs out of memory when the model fits

Video: *Why Your GPU Runs Out of Memory When the Model Fits* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

GPU memory for an LLM = **weights** (parameters × bytes per parameter) + **KV cache** (bytes per token × context ×
users) + activations and runtime. The weights decide whether the model loads; the KV cache decides how many people it serves.

| File | What it does |
|---|---|
| `kv_calc.py` | Any Hugging Face model id → weights in BF16 / FP8 / NVFP4, KV cache per token, and how many full-length conversations fit in N GiB. Standard library only. |
| `serve.sh` | Starts Qwen3-8B in vLLM (Docker) and prints only the memory lines of the startup log. Extra args go to vLLM. |
| `load.py` | Sends N long requests at once and prints running / waiting / KV cache % / preemptions every 2 s. |

```sh
python3 kv_calc.py                      # self-check
python3 kv_calc.py Qwen/Qwen3-8B --mem 80 --ctx 32768
python3 kv_calc.py unsloth/Llama-3.3-70B-Instruct --mem 121.69 --ctx 131072 --kv fp8
bash serve.sh --gpu-memory-utilization 0.3 --max-model-len 32768
python3 load.py --users 16 --prompt 20000 --out 120 --url http://localhost:8100
docker rm -f gpu-mem-demo
```

The KV formula: `2 (K and V) × layers × KV heads × head dim × bytes`. Hybrid models (a `layer_types` list in the
config) count only their full-attention layers. Results are upper bounds: activations and the runtime need memory too.

## Measured on my DGX Spark (2026-11-26)

My NVIDIA DGX Spark (GB10, 128 GB unified memory; the GPU sees 121.69 GiB), vLLM v0.29.0 (`vllm/vllm-openai:v0.29.0-aarch64`), Qwen/Qwen3-8B in BF16.

| Run | Result |
|---|---|
| `--gpu-memory-utilization 0.3 --max-model-len 32768` | weights 15.27 GiB · KV cache 18.96 GiB = 138,016 tokens (formula: 144 KiB/token → 138,062) · max concurrency 4.21x |
| same + `--kv-cache-dtype fp8` | KV cache 19.42 GiB = 282,864 tokens · 8.63x |
| `--max-model-len 40960 --kv-cache-memory 4294967296` | refuses to start: "5.62 GiB KV cache is needed, which is larger than the available KV cache memory (4.0 GiB) … estimated maximum model length is 29104" |
| `load.py --users 16 --prompt 20000 --out 120` against the BF16 server | 6 running, 10 waiting, KV cache up to 87.4%, 0 preempted; all done in 141 s |
| `kv_calc.py` Llama 3.3 70B, 121.69 GiB, 128k context, FP8 cache | BF16 131.4 GiB: does not fit · FP8 65.7 GiB: 2.8 users · NVFP4 37.0 GiB: 4.2 users |

On my DGX Spark `nvidia-smi` shows Memory-Usage "Not Supported": the GPU shares system memory with the CPU ([NVIDIA known issues](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html)).

## Learn more
- KV cache and memory: https://huggingface.co/blog/optimize-llm
- PagedAttention (vLLM): https://arxiv.org/abs/2309.06180
- vLLM memory tuning: https://docs.vllm.ai/en/latest/configuration/optimization.html
- DGX Spark hardware: https://docs.nvidia.com/dgx/dgx-spark/hardware.html
- NVFP4: https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/
