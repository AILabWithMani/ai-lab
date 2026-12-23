#!/bin/sh
# Qwen4-35B-A3B (Unsloth UD-Q4_K_XL GGUF) in llama-server on the DGX Spark, Anthropic API on 127.0.0.1:8092
#   ./serve.sh          thinking on  (Qwen's thinking-mode sampling)
#   ./serve.sh nothink  thinking off (Qwen's non-thinking sampling)
M=$HOME/ai-lab-demo/21/models/Qwen4-35B-A3B-GGUF/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf
if [ "$1" = nothink ]; then
  MODE='--reasoning-budget 0 --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0.0 --presence-penalty 1.5'
else
  MODE='--temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0'
fi
exec $HOME/ai-lab-demo/11/llama.cpp/build/bin/llama-server -m "$M" --alias qwen4-35b-a3b \
  --host 127.0.0.1 --port 8092 -ngl 999 -fa on --jinja -c 65536 -np 1 --metrics $MODE
