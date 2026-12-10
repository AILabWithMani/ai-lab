# 10 · DGX Spark: what can it actually run?

Video: *DGX Spark: What Can It Actually Run? 8B to 120B Tested* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

Six local LLMs from 8B to 120B parameters on my DGX Spark, measured with llama.cpp. The biggest one, gpt-oss-120b,
writes 12× faster than the smaller Llama 3.3 70B: writing speed is set by how many bytes each token reads from
memory, and a mixture-of-experts model reads only the experts it uses. `predict.py` works that out from the model
file before you run anything:

    tokens/s ≤ memory bandwidth (GB/s) ÷ GB read per token

| File | What it does |
|---|---|
| `predict.py <file.gguf>... [--bw 273] [--mem 128]` | Opens each GGUF, adds up the bytes one token reads (expert tensors counted at used/total, token embedding skipped: it is a lookup) and prints the speed ceiling for your memory bandwidth, and whether the file fits in `--mem` GB. Needs `pip install gguf`. |
| `dl.sh` | Downloads the six files from Hugging Face into `models/` (~158 GB, resumes). |
| `bench.sh` | The runs from the video: `llama-bench -ngl 99 -fa 1 -d 0,32768 -r 3` on every file in `models/`, then the same question to the 70B and the 120B with `llama-cli`. |

```sh
pip install gguf
sh dl.sh
python3 predict.py models/*.gguf                 # DGX Spark: 273 GB/s
python3 predict.py models/*.gguf --bw 1008 --mem 24   # e.g. an RTX 4090

# llama.cpp with CUDA, linked as bin/
git clone https://github.com/ggml-org/llama.cpp && cmake -S llama.cpp -B llama.cpp/build -DGGML_CUDA=ON && cmake --build llama.cpp/build -j
ln -s llama.cpp/build/bin bin
sh bench.sh
```

## Measured on my DGX Spark (2026-12-10)

llama.cpp build 8e23278 (CUDA 13.0, driver 580.159.03), whole model on the GPU, flash attention on, 3 repetitions.
tg128 = writing 128 tokens, pp512 = reading a 512-token prompt, tokens per second. Ceiling from `predict.py` at 273 GB/s.

| Model | file | type | GB read per token | ceiling | tg128 | share | pp512 | tg128 @ 32,768 | pp512 @ 32,768 |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-8B Q4_K_M | 5.0 GB | dense | 4.67 | 58.4 | 40.39 | 69% | 3,334.70 | 20.88 | 1,725.45 |
| gpt-oss-20b MXFP4 | 12.1 GB | experts 4/32 | 2.57 | 106.0 | 75.15 | 71% | 4,635.47 | 61.39 | 3,089.42 |
| Qwen3-30B-A3B Q4_K_M | 18.6 GB | experts 8/128 | 1.92 | 142.2 | 85.99 | 60% | 3,037.60 | 38.70 | 1,524.67 |
| Qwen3-32B Q4_K_M | 19.8 GB | dense | 19.32 | 14.1 | 10.20 | 72% | 782.47 | 7.38 | 435.55 |
| Llama-3.3-70B-Instruct Q4_K_M | 42.5 GB | dense | 41.92 | 6.5 | 4.61 | 71% | 364.44 | 3.80 | 248.20 |
| gpt-oss-120b MXFP4 | 63.4 GB | experts 4/128 | 3.59 | 76.0 | 56.16 | 74% | 1,433.76 | 42.14 | 1,312.68 |

Every model reached 60-74% of its ceiling, and the ceilings ranked all six in the measured order. `llama-cli`, 160
tokens of the same question: Llama 3.3 70B 4.6 t/s (~35 s), gpt-oss-120b 53.5 t/s (~3 s).

During the runs another model server (vLLM) stayed loaded on the Spark, idle (0 tokens served), holding 30 GB of memory.

## Links

- NVIDIA DGX Spark hardware: https://docs.nvidia.com/dgx/dgx-spark/hardware.html
- llama.cpp: https://github.com/ggml-org/llama.cpp
- Models: [gpt-oss-120b](https://huggingface.co/openai/gpt-oss-120b) · [gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b) · [Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B) · [Qwen3-32B](https://huggingface.co/Qwen/Qwen3-32B) · [Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) · [Llama 3.3 70B](https://huggingface.co/meta-llama/Llama-3.3-70B-Instruct)
