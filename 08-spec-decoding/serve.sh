#!/bin/sh
# serve.sh base|draft|ngram : Qwen3-8B with vLLM on port 8108, alone or with speculative decoding.
set -e
case $1 in
  base)  SPEC="" ;;
  draft) SPEC={"\"model\"":"\"Qwen/Qwen3-0.6B\"","\"num_speculative_tokens\"":${K:-4}} ;;
  ngram) SPEC={"\"method\"":"\"ngram\"","\"num_speculative_tokens\"":${K:-4},"\"prompt_lookup_max\"":4} ;;
  *) echo "usage: sh serve.sh base|draft|ngram"; exit 1 ;;
esac
docker rm -f lab08 >/dev/null 2>&1 || true
docker run -d --name lab08 --gpus all --ipc=host -p 127.0.0.1:8108:8000 -e HF_HUB_OFFLINE=1 \
  -v "$HOME/.cache/huggingface:/root/.cache/huggingface" vllm/vllm-openai:v0.29.0-aarch64 \
  Qwen/Qwen3-8B --served-model-name lab --gpu-memory-utilization 0.45 --max-model-len 8192 --max-num-seqs 64 \
  ${SPEC:+--speculative-config "$SPEC"} >/dev/null
echo "loading Qwen3-8B, speculative decoding: ${SPEC:-off}"
until curl -sf localhost:8108/health >/dev/null; do sleep 2
  docker ps -q -f name=lab08 | grep -q . || { docker logs --tail 30 lab08; exit 1; }
done
echo ready
