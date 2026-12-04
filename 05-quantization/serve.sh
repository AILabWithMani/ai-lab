#!/bin/sh
# serve.sh bf16|fp8|nvfp4 : serve Qwen3-8B in that number format with vLLM on port 8105.
# Waits until the server is up, then prints how much memory the weights took.
set -e
case $1 in
  bf16)  M=Qwen/Qwen3-8B ;;
  fp8)   M=Qwen/Qwen3-8B-FP8 ;;
  nvfp4) M=nvidia/Qwen3-8B-NVFP4 ;;
  *) echo "usage: sh serve.sh bf16|fp8|nvfp4"; exit 1 ;;
esac
docker rm -f qwen8b >/dev/null 2>&1 || true
docker run -d --name qwen8b --gpus all --ipc=host -p 127.0.0.1:8105:8000 -e HF_HUB_OFFLINE=1 \
  -v "$HOME/.cache/huggingface:/root/.cache/huggingface" vllm/vllm-openai:v0.29.0-aarch64 \
  "$M" --served-model-name qwen3-8b --gpu-memory-utilization 0.3 --max-model-len 8192 --max-num-seqs 64 >/dev/null
echo "loading $M ..."
until curl -sf localhost:8105/health >/dev/null; do
  sleep 2
  docker ps -q -f name=qwen8b | grep -q . || { docker logs --tail 30 qwen8b; exit 1; }
done
docker logs qwen8b 2>&1 | grep -o "Model loading took .*" | head -1
