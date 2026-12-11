#!/bin/sh
# bench.sh: the runs from the video, the same on a Mac (Metal) and a DGX Spark (CUDA).
# Writing (tg128) and reading (pp512) speed of every GGUF in models/, in an empty chat and 32,768 tokens in,
# then one question to the 30B experts model to see the speed. Needs llama.cpp b13146 in bin/ (see README).
for m in models/*.gguf; do
  bin/llama-bench -m "$m" -ngl 99 -fa 1 -d 0,32768 -r 3
done
Q="In three sentences: why does memory bandwidth limit how fast an LLM writes?"
bin/llama-cli -m models/Qwen3-30B-A3B-Q4_K_M.gguf -ngl 99 -fa on -st -n 160 -p "$Q"
