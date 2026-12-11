# 11 · Mac mini vs DGX Spark for local AI

Video: *Mac mini vs DGX Spark for Local AI: Same Models, Real Numbers* on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

The same five local LLMs on my Mac mini (M5 Pro, 64 GB) and my DGX Spark (128 GB), with the same llama.cpp release
and the same files. The Mac reads its memory faster (Apple: 307 GB/s, NVIDIA: 273 GB/s), so it **writes** faster on
every model. The Spark's GPU does more maths, so it **reads your prompt** 1.6-2.9× faster, ~4× deep into a long chat.
And only the Spark fits a 120B model: the Mac's GPU may use 55.7 of its 64 GB.

| File | What it does |
|---|---|
| `predict.py <file.gguf>... [--bw 273] [--mem 128]` | Opens each GGUF, adds up the bytes one token reads (expert tensors at used/total, token embedding skipped) and prints the writing-speed ceiling `bandwidth ÷ GB per token`, and whether it fits in `--mem` GB. Same as in [10](../10-dgx-spark-what-runs/). Needs `pip install gguf`. |
| `dl.sh` | Downloads the five files from Hugging Face into `models/` (~98 GB, resumes). |
| `bench.sh` | The runs from the video: `llama-bench -ngl 99 -fa 1 -d 0,32768 -r 3` on every file, then one question to Qwen3-30B-A3B with `llama-cli`. |

```sh
pip install gguf
sh dl.sh
python3 predict.py models/*.gguf --bw 307 --mem 55.7   # Mac mini M5 Pro, 64 GB (GPU limit from llama-cli --list-devices)
python3 predict.py models/*.gguf --bw 273 --mem 128    # DGX Spark

# Mac: the official llama.cpp build, no compiler needed
curl -LO https://github.com/ggml-org/llama.cpp/releases/download/b13146/llama-b13146-bin-macos-arm64.tar.gz
tar xzf llama-b13146-bin-macos-arm64.tar.gz && ln -s llama-b13146 bin
# DGX Spark: the same release, built with CUDA
git clone --depth 1 --branch b13146 https://github.com/ggml-org/llama.cpp
cmake -S llama.cpp -B llama.cpp/build -DGGML_CUDA=ON && cmake --build llama.cpp/build -j --target llama-bench llama-cli
ln -s llama.cpp/build/bin bin

sh bench.sh
```

## Measured (2026-12-10)

llama.cpp b13146 (commit ade3100) on both, whole model on the GPU, flash attention on, mean of 3 runs, tokens per
second. tg128 = writing 128 tokens, pp512 = reading a 512-token prompt, "@ 32k" = with 32,768 tokens already in the
chat. Mac mini: M5 Pro, 18-core CPU, 20-core GPU, 64 GB, Metal. DGX Spark: GB10, CUDA; an idle model server held
30 GB (0 tokens served during the runs). For the 70B on the Mac a Docker VM (~20 GB) was stopped first.

| Model | Mac tg128 | Spark tg128 | Mac pp512 | Spark pp512 | Mac tg128 @ 32k | Spark tg128 @ 32k | Mac pp512 @ 32k | Spark pp512 @ 32k |
|---|---|---|---|---|---|---|---|---|
| Qwen3-8B Q4_K_M | 55.59 | 43.35 | 1,431.96 | 3,390.93 | 27.81 | 21.42 | 392.31 | 1,507.76 |
| gpt-oss-20b MXFP4 | 92.07 | 78.07 | 2,047.21 | 4,932.24 | 60.05 | 63.19 | 812.67 | 3,115.10 |
| Qwen3-30B-A3B Q4_K_M | 102.71 | 88.09 | 2,017.84 | 3,289.61 | 33.19 | 38.39 | 339.71 | 1,545.16 |
| Qwen3-32B Q4_K_M | 14.26 | 10.19 | 335.30 | 902.29 | 8.07 | 7.35 | 103.67 | 447.94 |
| Llama-3.3-70B-Instruct Q4_K_M | 6.74 | 4.45 | 145.70 | 422.31 | 4.65 | 3.65 | 66.74 | 268.08 |

Ceilings from `predict.py` (Mac 307 GB/s / Spark 273 GB/s): 8B 65.7 / 58.4 · 20B 119.2 / 106.2 · 30B-A3B 159.9 / 142.2 ·
32B 15.9 / 14.1 · 70B 7.3 / 6.5. On the dense models the Mac reached 85-92% of its ceiling, the Spark 68-74%.

Fits: Llama 3.3 70B is 42.5 GB, and a 32,768-token chat adds 10.7 GB of KV cache (2 × 80 layers × 8 KV heads × 128
× 2 bytes per token), 53.2 GB in all: just under the Mac's 55.7 GB. gpt-oss-120b (63.4 GB) does not fit on the Mac.
