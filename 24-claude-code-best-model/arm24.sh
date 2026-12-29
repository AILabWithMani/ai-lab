#!/bin/bash
# arm24.sh <arm>: like arm.sh, but 3 workers at once (6 tasks x 2 trials), then ALWAYS stop llama-server, restart vllm-qwen38.
cd ~/ai-lab-demo/23 || exit 1
a=$1; SP=
cleanup() { [ -n "$SP" ] && kill "$SP" 2>/dev/null && wait "$SP" 2>/dev/null; docker start vllm-qwen38; echo "cleanup done $(date)"; }
trap cleanup EXIT; trap 'exit 130' INT TERM
docker stop vllm-qwen38
./serve.sh "$a" > "server-$a.log" 2>&1 & SP=$!
until curl -sf 127.0.0.1:8092/health >/dev/null; do sleep 5; kill -0 "$SP" 2>/dev/null || { echo "llama-server died"; exit 1; }; done
echo "serving $a $(date)"
for g in t01_hooks,t10_index t03_atomic,t09_cli t05_trace,t06_perf; do ONLY=$g .venv/bin/python run.py all "$a" 2 & W="$W $!"; done
wait $W; echo "ARM $a DONE $(date)"
