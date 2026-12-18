#!/bin/sh
# fit.sh <model> <context>: load the model fully on the GPU, ask one question, and print llama.cpp's own lines:
# the memory breakdown (weights + conversation + compute), speed, errors.
#   ./fit.sh Qwen3-8B-Q4_K_M 32768
m=$1; c=$2; L=${LLAMA:-$( [ -x bin/llama-cli ] && echo bin || echo ../11/bin )}
echo "== $m, context $c tokens"
LD_LIBRARY_PATH=$L $L/llama-cli -m models/$m.gguf -ngl 99 -fa on -fit off -st -n 64 -c $c \
  -p "Explain what a GPU is in two sentences." -v 2>&1 < /dev/null |
  grep -aE "memory breakdown|memory_breakdown_print: \| +- [A-Z]|Generation:|error:" |
  grep -av Host | tr -d '\010\r' | sed -E 's/^(Loading model[.]+ )?[-|\\/ ]+//; s/^[0-9.]+ [A-Z] +//; s/^[a-z_]+: +//; s/ +/ /g'
