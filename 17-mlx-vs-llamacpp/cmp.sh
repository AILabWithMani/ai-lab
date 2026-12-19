#!/bin/sh
# cmp.sh <mlx-model> <gguf> <tokens>: the same model in both engines on this Mac, each with its own benchmark tool.
# Prints how fast each one reads a prompt of <tokens> tokens and writes 128 more after it, and MLX's peak memory.
#   ./cmp.sh Qwen3-8B-4bit Qwen3-8B-Q4_K_M 4096
mlx=$1; gguf=$2; n=$3
echo "== MLX (mlx-lm $(.venv/bin/python -c 'import mlx_lm; print(mlx_lm.__version__)'))  $mlx, prompt $n tokens"
.venv/bin/mlx_lm.benchmark --model mlx-community/$mlx -p $n -g 128 -n 1 2>&1 | grep -E "^Trial" |
  sed -E 's/Trial 1: +prompt_tps=([0-9]+)\.[0-9]+, generation_tps=([0-9.]+), peak_memory=([0-9.]+).*/  read the prompt: \1 tok\/s   wrote: \2 tok\/s   peak memory: \3 GB/'
echo "== llama.cpp (b13146)  $gguf, prompt $n tokens"
DYLD_LIBRARY_PATH=bin-llama bin-llama/llama-bench -m models/$gguf.gguf -ngl 99 -fa 1 -r 1 -p $n -n 0 -o csv 2>/dev/null |
  awk -F'"' 'NR>1{printf "  read the prompt: %d tok/s", $(NF-3)}'
DYLD_LIBRARY_PATH=bin-llama bin-llama/llama-bench -m models/$gguf.gguf -ngl 99 -fa 1 -r 1 -p 0 -n 128 -d $n -o csv 2>/dev/null |
  awk -F'"' 'NR>1{printf "   wrote: %.1f tok/s\n", $(NF-3)}'
