#!/bin/sh
# serve.sh <hf model> : one model with vLLM on port 8112, tool calls parsed by the Qwen3 (hermes) parser.
set -e
docker rm -f lab12 >/dev/null 2>&1 || true
docker run -d --name lab12 --gpus all --ipc=host -p 127.0.0.1:8112:8000 -e HF_HUB_OFFLINE=${OFFLINE:-1} \
  -v "$HOME/.cache/huggingface:/root/.cache/huggingface" vllm/vllm-openai:v0.29.0-aarch64 \
  "$1" --served-model-name lab --gpu-memory-utilization ${MEM:-0.45} --max-model-len 32768 --max-num-seqs 16 \
  --enable-auto-tool-choice --tool-call-parser hermes --reasoning-parser qwen3 ${EXTRA} >/dev/null
echo "loading $1"
until curl -sf localhost:8112/health >/dev/null; do sleep 2
  docker ps -q -f name=lab12 | grep -q . || { docker logs --tail 30 lab12; exit 1; }
done
echo ready
