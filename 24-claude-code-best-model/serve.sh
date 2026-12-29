#!/bin/sh
# Qwen4-35B-A3B (Unsloth GGUF) in llama-server on the DGX Spark, Anthropic API on 127.0.0.1:8092, thinking off.
#   ./serve.sh q2|q3|q4|q8
# Same flags as video 21's `serve.sh nothink`. 64K context: run.py sets CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536 to match.
case "$1" in
  q2) D=$HOME/ai-lab-demo/23/models/Qwen4-35B-A3B-GGUF/UD-Q2_K_XL ;;
  q3) D=$HOME/ai-lab-demo/23/models/Qwen4-35B-A3B-GGUF/UD-Q3_K_XL ;;
  q4) D=$HOME/ai-lab-demo/21/models/Qwen4-35B-A3B-GGUF/UD-Q4_K_XL ;;
  q4big) D=$HOME/ai-lab-demo/21/models/Qwen4-35B-A3B-GGUF/UD-Q4_K_XL; CTX=131072 ;;
  q8) D=$HOME/ai-lab-demo/23/models/Qwen4-35B-A3B-GGUF/Q8_0 ;;
  cnq4|cnq8|oss120|q4p) exec $(dirname "$0")/serve24.sh "$1" ;;
  *) echo "usage: $0 q2|q3|q4|q8|q4big" >&2; exit 2 ;;
esac
M=$(ls "$D"/*.gguf | head -1)     # first shard; llama.cpp loads the rest
[ -f "$M" ] || { echo "no GGUF in $D" >&2; exit 1; }
exec $HOME/ai-lab-demo/11/llama.cpp/build/bin/llama-server -m "$M" --alias qwen4-35b-a3b \
  --host 127.0.0.1 --port 8092 -ngl 999 -fa on --jinja -c ${CTX:-65536} -np 1 --metrics \
  --reasoning-budget 0 --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0.0 --presence-penalty 1.5
