#!/bin/sh
# serve.sh ollama|ollama32|llama|vllm|vllm4 : start one server the way the video did (one at a time).
# Ollama 11500, llama.cpp 8130, vLLM 8131. Model file: models/Qwen3-8B-Q4_K_M.gguf (Ollama, llama.cpp).
set -e
case $1 in
  ollama)   OLLAMA_HOST=127.0.0.1:11500 OLLAMA_MODELS=$PWD/ollama-models ollama serve > ollama.log 2>&1 &
            sleep 3; OLLAMA_HOST=127.0.0.1:11500 OLLAMA_MODELS=$PWD/ollama-models ollama create lab -f Modelfile ;;
  ollama32) OLLAMA_NUM_PARALLEL=32 OLLAMA_CONTEXT_LENGTH=4096 OLLAMA_HOST=127.0.0.1:11500 \
            OLLAMA_MODELS=$PWD/ollama-models ollama serve > ollama32.log 2>&1 & ;;
  llama)    llama-server -m models/Qwen3-8B-Q4_K_M.gguf -ngl 99 -np 32 -kvu -c 65536 --port 8130 > llama.log 2>&1 & ;;
  vllm)     docker run -d --name lab13 --gpus all --ipc=host -p 127.0.0.1:8131:8000 -v ~/.cache/huggingface:/root/.cache/huggingface \
              vllm/vllm-openai:v0.29.0-aarch64 Qwen/Qwen3-8B --served-model-name lab ;;
  vllm4)    docker run -d --name lab13 --gpus all --ipc=host -p 127.0.0.1:8131:8000 -v ~/.cache/huggingface:/root/.cache/huggingface \
              vllm/vllm-openai:v0.29.0-aarch64 nvidia/Qwen3-8B-NVFP4 --served-model-name lab ;;
  *) echo "usage: sh serve.sh ollama|ollama32|llama|vllm|vllm4"; exit 1 ;;
esac
