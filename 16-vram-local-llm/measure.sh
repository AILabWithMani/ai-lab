#!/bin/sh
# measure.sh: how much memory each model really uses, at a short and a long context.
# Runs llama.cpp (llama-cli, all layers on the GPU, flash attention) once per model x context and keeps
# llama.cpp's own memory breakdown line: model weights + KV cache (the conversation) + compute buffers, in MiB.
#   LLAMA=~/llama.cpp/build/bin MODELS=./models ./measure.sh > results.csv
# Output columns: model,ctx,total_mib,weights_mib,kv_mib,compute_mib,gen_tok_s  (blank total = did not fit)
LLAMA=${LLAMA:-./bin}; MODELS=${MODELS:-./models}
export LD_LIBRARY_PATH=$LLAMA
echo "model,ctx,total_mib,weights_mib,kv_mib,compute_mib,gen_tok_s"
for m in "$MODELS"/*.gguf; do
  for c in 4096 32768; do
    out=$("$LLAMA"/llama-cli -m "$m" -ngl 99 -fa on -fit off -st -n 64 -c $c -p "Explain what a GPU is in two sentences." -v 2>&1 < /dev/null)
    # first GPU line (CUDA0 on the Spark, MTL0 on a Mac), e.g.: | - CUDA0 (GB10) | 124610 = 32994 + (5139 = 4455 + 576 + 108) + 86476 |
    mem=$(echo "$out" | grep -a -E "memory_breakdown_print: \| +- " | grep -av "Host" | head -1 | sed -E 's/.*\((.*)\).*/\1/; s/[=+]/ /g')
    tps=$(echo "$out" | grep -aoE "Generation: [0-9.]+" | tail -1 | cut -d" " -f2)
    set -- $mem
    echo "$(basename "$m" .gguf),$c,$1,$2,$3,$4,$tps"
  done
done
