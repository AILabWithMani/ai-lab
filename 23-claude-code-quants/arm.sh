#!/bin/bash
# arm.sh <quant> [trials]: stop vllm-qwen38, serve the quant, run every task, then ALWAYS stop
# llama-server and restart vllm-qwen38 (also on failure or Ctrl-C).
cd ~/ai-lab-demo/23 || exit 1
q=$1; n=${2:-1}
SP=
cleanup() {
  [ -n "$SP" ] && kill "$SP" 2>/dev/null && wait "$SP" 2>/dev/null
  docker start vllm-qwen38
  echo "cleanup done: llama-server stopped, vllm-qwen38 started $(date)"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
docker stop vllm-qwen38
./serve.sh "$q" > "server-$q.log" 2>&1 & SP=$!
until curl -sf 127.0.0.1:8092/health >/dev/null; do sleep 5; kill -0 "$SP" 2>/dev/null || { echo "llama-server died"; exit 1; }; done
echo "serving $(.venv/bin/python -c 'import run; print(run.served_quant())') $(date)"
.venv/bin/python run.py all "$q" "$n"
