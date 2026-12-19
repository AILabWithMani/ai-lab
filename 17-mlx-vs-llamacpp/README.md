# 17 · MLX vs llama.cpp on a Mac mini

Video: [*MLX vs llama.cpp on Mac mini: Which Is Faster?*](https://youtu.be/j6MWN70TjIs) on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

The same models run in Apple's [MLX](https://github.com/ml-explore/mlx-lm) and in [llama.cpp](https://github.com/ggml-org/llama.cpp)
on my Mac mini (M5 Pro, 64 GB, macOS 27.0), each through its own benchmark tool with the same prompt lengths. I also
check which engine Ollama uses on a Mac, and what the macOS GPU memory limit (`iogpu.wired_limit_mb`) does to a 120B model.

| File | What it does |
|---|---|
| `cmp.sh <mlx-model> <gguf> <tokens>` | One model in both engines: prompt reading speed, writing speed for 128 tokens after the prompt, and MLX peak memory. |
| `bench.sh` | `cmp.sh` with 3 trials for several models; logs go to `out/`. `table.py` turns them into a CSV. |
| `ollama_bench.py`, `olla.sh` | The same Qwen3.5-9B in Ollama as a GGUF tag and as an MLX (NVFP4) tag. `olla.sh` prints which engine Ollama started. |
| `gen120.sh` | One short question to gpt-oss-120b in MLX. It prints the current GPU limit, MLX's memory warning, and then the speed or the error. |
| `results-dryrun-2026-12-18.csv` | The 3-trial dry run. |

Setup on the Mac, folder `~/ai-lab-demo/17`:

```sh
curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=$PWD/bin UV_NO_MODIFY_PATH=1 sh
./bin/uv venv --python 3.12 .venv && ./bin/uv pip install --python .venv/bin/python mlx-lm==0.32.2
ln -s <your llama.cpp build>/bin bin-llama      # llama.cpp b13146, Metal
ln -s <folder with the .gguf files> models
./cmp.sh Qwen3-8B-4bit Qwen3-8B-Q4_K_M 4096     # MLX models download from mlx-community on first use
```

For `olla.sh`, run Ollama on port 11555: `OLLAMA_HOST=127.0.0.1:11555 ollama serve > ollama-serve.log 2>&1 &`.

## Measured on my Mac mini (2026-12-18, recorded runs)

Tokens per second, MLX / llama.cpp. "Read" is the prompt (4,096 or 32,768 tokens); "write" is 128 tokens after it.

| Model (4-bit) | Read 4K | Read 32K | Write after 4K | Write after 32K | Memory at 32K, GB |
|---|---|---|---|---|---|
| Qwen3-8B | 1,984 / 1,258 | 1,017 / 591 | 54.9 / 49.3 | 29.9 / 27.5 | 10.1 / 9.6 |
| gpt-oss-20b | 3,357 / 1,926 | 2,268 / 1,138 | 83.6 / **86.0** | 62.8 / 60.1 | 13.7 / 12.4 |
| Qwen3-30B-A3B | 3,000 / 1,605 | 1,152 / 557 | 92.2 / 82.3 | 43.8 / 32.5 | 21.0 / 21.7 |
| Qwen3-32B | 369 / 260 | 243 / 148 | 14.3 / 12.9 | 9.6 / 8.0 | 27.8 / 28.2 |

- **Reading the prompt:** MLX is 1.4-2.1× faster.
- **Writing:** MLX is faster in 7 of 8 cases; llama.cpp wins gpt-oss-20b after a 4K prompt.
- **Memory:** about the same. MLX shows its peak; the llama.cpp numbers are its reported total from video 16.
- **Files:** MLX's 4-bit files are a little smaller (Qwen3-8B: 4.6 vs 5.0 GB).

**Ollama 0.40.18** (Qwen3.5-9B, 5,332-token prompt, average of 3 runs):
- The GGUF tag runs on llama-server: read 1,164 tok/s, write 47.7.
- The `nvfp4` tag runs on Ollama's MLX runner: read 1,510 tok/s, write 46.2.

**gpt-oss-120b in MLX:**
- At the default limit, macOS lets the GPU use 53,084 MB, and MLX says the model needs 60,450 MB. It fails with
  "Insufficient Memory".
- After `sudo sysctl iogpu.wired_limit_mb=61440`, one short answer ran at 59.7 tok/s, peak 63.5 GB.
- At that limit, a 4,096-token prompt froze the Mac. macOS restarted it after 93 s (kernel panic, watchdog timeout).
  Leave memory for macOS. The setting resets at restart, or `sudo sysctl iogpu.wired_limit_mb=0` sets it back.
