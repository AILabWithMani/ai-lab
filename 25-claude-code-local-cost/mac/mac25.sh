#!/bin/sh
# mac25.sh [task]: AI Lab #25 Mac mini power. Serve Qwen4 Q4 (part 2's serve.sh, same flags as Spark q4p),
# 120 s idle, then one scored run with macmon (no sudo) every 1 s -> power/mac-q4p-<task>-{idle,run}.jsonl.
cd ~/ai-lab-demo/25 || exit 1
T=${1:-t05_trace}; export PATH=$HOME/.local/bin:$PATH
mkdir -p power
../22/serve.sh > server-mac.log 2>&1 & SP=$!
trap 'kill $SP 2>/dev/null; kill $PP 2>/dev/null' EXIT
until curl -sf 127.0.0.1:8092/health >/dev/null; do sleep 5; kill -0 $SP 2>/dev/null || { echo "llama-server died"; exit 1; }; done
echo "serving $(date)"
bin/macmon pipe -i 1000 > power/mac-q4p-$T-idle.jsonl & PP=$!; sleep 120; kill $PP
bin/macmon pipe -i 1000 > power/mac-q4p-$T-run.jsonl & PP=$!
ONLY=$T .venv/bin/python run.py all q4p 1
kill $PP; echo "MAC DONE $(date)"
