#!/bin/sh
# #24 models in llama-server, Anthropic API on 127.0.0.1:8092, 3 parallel slots of 64K each (same per-run context as #23).
# Sampling: each model card's recommendation (Qwen3-Coder-Next: 1.0/0.95/40; gpt-oss: 1.0/1.0).
M24=$HOME/ai-lab-demo/24/models/Qwen3-Coder-Next-GGUF
case "$1" in
  cnq4) M=$M24/Qwen3-Coder-Next-UD-Q4_K_XL.gguf; A=qwen3-coder-next; S="--temp 1.0 --top-p 0.95 --top-k 40" ;;
  cnq8) M=$M24/Q8_0/Qwen3-Coder-Next-Q8_0-00001-of-00003.gguf; A=qwen3-coder-next; S="--temp 1.0 --top-p 0.95 --top-k 40" ;;
  oss120) M=$HOME/ai-lab-demo/10/models/gpt-oss-120b-MXFP4.gguf; A=gpt-oss-120b; S="--temp 1.0 --top-p 1.0" ;;
  q4p) M=$(ls $HOME/ai-lab-demo/21/models/Qwen4-35B-A3B-GGUF/UD-Q4_K_XL/*.gguf | head -1); A=qwen4-35b-a3b; S="--reasoning-budget 0 --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0.0 --presence-penalty 1.5" ;;
  *) echo "usage: $0 cnq4|cnq8|oss120" >&2; exit 2 ;;
esac
exec $HOME/ai-lab-demo/11/llama.cpp/build/bin/llama-server -m "$M" --alias $A \
  --host 127.0.0.1 --port 8092 -ngl 999 -fa on --jinja -c 196608 -np 3 --metrics $S
