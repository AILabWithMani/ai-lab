#!/bin/bash
# Start Qwen3-8B in vLLM and print only the memory lines of its startup log.
# usage: bash serve.sh [extra vllm args]      (server stays up on :8100; stop with: docker rm -f gpu-mem-demo)
NAME=gpu-mem-demo
docker rm -f $NAME >/dev/null 2>&1
docker run -d --name $NAME --gpus all --ipc host --network host \
  -v ~/.cache/huggingface:/root/.cache/huggingface -v ~/.cache/vllm:/root/.cache/vllm \
  -e HF_HUB_OFFLINE=1 vllm/vllm-openai:v0.29.0-aarch64 Qwen/Qwen3-8B --port 8100 "$@" >/dev/null
while IFS= read -r l; do
  case "$l" in
    *"Model loading took"*|*"Available KV cache memory"*|*"GPU KV cache size"*) echo "${l#*] }" ;;
    *Error:*|*"error:"*) echo "${l#*] }"; break ;;
    *"startup complete"*) echo "server ready on :8100"; break ;;
  esac
done < <(docker logs -f $NAME 2>&1)
