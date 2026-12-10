#!/bin/sh
# bench.sh: the runs from the video. Writing (tg128) and reading (pp512) speed of every GGUF in models/,
# in an empty chat and 32,768 tokens in. Needs a CUDA build of llama.cpp in bin/ (see README).
for m in models/*.gguf; do
  bin/llama-bench -m "$m" -ngl 99 -fa 1 -d 0,32768 -r 3
done
# side by side: how it feels
Q="In three sentences: why does memory bandwidth limit how fast an LLM writes?"
for m in models/Llama-3.3-70B-Instruct-Q4_K_M.gguf models/gpt-oss-120b-MXFP4.gguf; do
  [ -f "$m" ] && bin/llama-cli -m "$m" -ngl 99 -fa on -st -n 160 -p "$Q"
done
