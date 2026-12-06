# serve.sh on|off: Qwen3-30B-A3B on vLLM with prefix caching on or off (port 8107, this machine only)
set -e
case $1 in on) C=--enable-prefix-caching ;; off) C=--no-enable-prefix-caching ;; *) echo "usage: sh serve.sh on|off"; exit 1 ;; esac
docker rm -f lab07 >/dev/null 2>&1 || true
docker run -d --name lab07 --gpus all --ipc=host -p 127.0.0.1:8107:8000 -e HF_HUB_OFFLINE=1 \
  -v "$HOME/.cache/huggingface:/root/.cache/huggingface" vllm/vllm-openai:v0.29.0-aarch64 \
  Qwen/Qwen3-30B-A3B --served-model-name lab --gpu-memory-utilization 0.55 --max-model-len 32768 \
  --enable-auto-tool-choice --tool-call-parser hermes --enable-prompt-tokens-details $C >/dev/null
echo "loading Qwen3-30B-A3B, prefix caching $1 ..."
until curl -sf localhost:8107/health >/dev/null; do sleep 2
  docker ps -q -f name=lab07 | grep -q . || { docker logs --tail 30 lab07; exit 1; }
done
docker logs lab07 2>&1 | grep -oE "(Model loading took|GPU KV cache size).*" | head -2
