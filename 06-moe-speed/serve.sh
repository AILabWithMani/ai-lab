#!/bin/sh
# serve.sh dense|moe : serve Qwen3-8B (dense) or Qwen3-30B-A3B (mixture of experts) with vLLM on port 8106.
# Same settings for both. Waits until the server is up, prints how much memory the weights took.
set -e
case $1 in
  dense) M=Qwen/Qwen3-8B ;;
  moe)   M=Qwen/Qwen3-30B-A3B ;;
  *) echo "usage: sh serve.sh dense|moe"; exit 1 ;;
esac
docker rm -f lab06 >/dev/null 2>&1 || true
docker run -d --name lab06 --gpus all --ipc=host -p 127.0.0.1:8106:8000 -e HF_HUB_OFFLINE=1 \
  -v "$HOME/.cache/huggingface:/root/.cache/huggingface" vllm/vllm-openai:v0.29.0-aarch64 \
  "$M" --served-model-name lab --gpu-memory-utilization 0.55 --max-model-len 8192 --max-num-seqs 64 >/dev/null
echo "loading $M ..."
until curl -sf localhost:8106/health >/dev/null; do
  sleep 2
  docker ps -q -f name=lab06 | grep -q . || { docker logs --tail 30 lab06; exit 1; }
done
docker logs lab06 2>&1 | grep -o "Model loading took .*" | head -1
