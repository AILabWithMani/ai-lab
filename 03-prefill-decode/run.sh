#!/bin/sh
# The exact runs from the video: build llama.cpp, download Qwen3-8B (4-bit and 8-bit), measure prefill (pp512) and
# decode (tg128), then batching. Works on a laptop CPU, a Mac, or an NVIDIA GPU.
#   sh run.sh            # CPU only (any machine)
#   sh run.sh cuda       # NVIDIA GPU (needs the CUDA toolkit)
set -e
GPU=$1
[ -d llama.cpp ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp
B=build-cpu; FLAGS="-DGGML_CUDA=OFF"
[ "$GPU" = cuda ] && { B=build; FLAGS="-DGGML_CUDA=ON"; }
cmake -S llama.cpp -B llama.cpp/$B $FLAGS -DLLAMA_CURL=OFF
cmake --build llama.cpp/$B -j --target llama-bench llama-batched-bench
mkdir -p models
for f in Qwen3-8B-Q4_K_M.gguf Qwen3-8B-Q8_0.gguf; do    # 5.0 GB + 8.7 GB
  [ -f models/$f ] || curl -L -o models/$f https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/main/$f
done

python3 predict.py models/Qwen3-8B-Q4_K_M.gguf        # the ceiling on common machines; add --bw <yours>
llama.cpp/$B/bin/llama-bench -m models/Qwen3-8B-Q4_K_M.gguf -m models/Qwen3-8B-Q8_0.gguf   # CPU: add -t <fast cores>
llama.cpp/$B/bin/llama-batched-bench -m models/Qwen3-8B-Q4_K_M.gguf -c 40000 -npp 512 -ntg 128 -npl 1,4,16,32 2>/dev/null
