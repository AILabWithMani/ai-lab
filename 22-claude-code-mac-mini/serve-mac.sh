#!/bin/sh
# Qwen4-35B-A3B (Unsloth UD-Q4_K_XL GGUF) in llama-server on the Mac mini (Metal), Anthropic API on 127.0.0.1:8092
# Same flags as the DGX Spark run (ai-lab 21/serve.sh nothink): thinking off, 64K context.
M=$HOME/ai-lab-demo/22/models/Qwen4-35B-A3B-GGUF/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf
exec $HOME/ai-lab-demo/11/bin/llama-server -m "$M" --alias qwen4-35b-a3b \
  --host 127.0.0.1 --port 8092 -ngl 999 -fa on --jinja -c 65536 -np 1 --metrics \
  --reasoning-budget 0 --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0.0 --presence-penalty 1.5
