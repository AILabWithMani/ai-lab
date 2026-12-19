#!/bin/sh
# bench.sh: the same models in MLX (mlx-lm) and llama.cpp on this Mac, each engine with its own benchmark tool.
# Prompt speed for a 4,096 and a 32,768-token prompt; writing speed for 128 tokens after 4,096 and 32,768 tokens.
#   ./bench.sh "Qwen3-8B-4bit:Qwen3-8B-Q4_K_M" ...  (MLX repo name : GGUF file name)   -> logs in out/
mkdir -p out
for pair in "$@"; do
  mlx=${pair%%:*}; gguf=${pair##*:}
  for p in 4096 32768; do
    echo "== MLX $mlx p=$p"
    .venv/bin/mlx_lm.benchmark --model mlx-community/$mlx -p $p -g 128 -n 3 2>&1 | grep -E "Trial|Averages"
  done | tee out/mlx-$mlx.log
  echo "== llama.cpp $gguf" | tee out/llama-$gguf.log
  DYLD_LIBRARY_PATH=bin-llama bin-llama/llama-bench -m models/$gguf.gguf -ngl 99 -fa 1 -r 3 -p 4096,32768 -n 0 -o csv 2>/dev/null | tee -a out/llama-$gguf.log
  DYLD_LIBRARY_PATH=bin-llama bin-llama/llama-bench -m models/$gguf.gguf -ngl 99 -fa 1 -r 3 -p 0 -n 128 -d 4096,32768 -o csv 2>/dev/null | tee -a out/llama-$gguf.log
done
echo BENCHDONE
