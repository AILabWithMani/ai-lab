#!/bin/bash
# solo24.sh <task> [arms...]: AI Lab #24 times + #25 power. Per arm: stop vllm-qwen38, serve (serve24.sh, same
# settings as the scored runs), 120 s idle power baseline, then one screen-recorded run (record24.sh) with
# nvidia-smi power at 1 s -> power/<arm>-<task>-{idle,run}.csv. vllm-qwen38 is ALWAYS restarted at the end.
cd ~/ai-lab-demo/23 || exit 1
T=$1; shift; SP=; PP=
cleanup(){ [ -n "$PP" ] && kill $PP 2>/dev/null; [ -n "$SP" ] && kill "$SP" 2>/dev/null && wait "$SP" 2>/dev/null; docker start vllm-qwen38; echo "cleanup done $(date)"; }
trap cleanup EXIT; trap 'exit 130' INT TERM
mkdir -p power; docker stop vllm-qwen38
pw(){ nvidia-smi --query-gpu=timestamp,power.draw,utilization.gpu --format=csv,noheader,nounits -lms 1000 > "$1" & PP=$!; }
for a in ${@:-q4p cnq4 oss120 cnq8}; do
  ./serve.sh $a > server-solo-$a.log 2>&1 & SP=$!
  until curl -sf 127.0.0.1:8092/health >/dev/null; do sleep 5; kill -0 $SP 2>/dev/null || { echo "llama-server died"; exit 1; }; done
  pw power/$a-$T-idle.csv; sleep 120; kill $PP; PP=
  pw power/$a-$T-run.csv; ./termrec/record24.sh $a $T; kill $PP; PP=
  kill $SP; wait $SP 2>/dev/null; SP=
done
ls -la rec/$T-*.mp4 power/
