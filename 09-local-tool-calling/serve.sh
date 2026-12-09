#!/bin/sh
# serve.sh <hf model> : one model with vLLM (Docker) on localhost:8109, tool calls parsed by the Qwen3 (hermes) parser.
# The image is for ARM64 (DGX Spark); on an x86 machine use vllm/vllm-openai:v0.29.0.
set -e
[ -n "$1" ] || { echo "usage: sh serve.sh Qwen/Qwen3-0.6B"; exit 1; }
docker rm -f lab09 >/dev/null 2>&1 || true
docker run -d --name lab09 --gpus all --ipc=host -p 127.0.0.1:8109:8000 -e HF_HUB_OFFLINE=${OFFLINE:-0} \
  -v "$HOME/.cache/huggingface:/root/.cache/huggingface" vllm/vllm-openai:v0.29.0-aarch64 \
  "$1" --served-model-name lab --gpu-memory-utilization ${MEM:-0.45} --max-model-len 8192 --max-num-seqs 16 \
  --enable-auto-tool-choice --tool-call-parser hermes --reasoning-parser qwen3 >/dev/null
echo "loading $1"
until curl -sf localhost:8109/health >/dev/null; do sleep 2
  docker ps -q -f name=lab09 | grep -q . || { docker logs --tail 30 lab09; exit 1; }
done
echo ready
