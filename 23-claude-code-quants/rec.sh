#!/bin/bash
# rec.sh <task> [quants...]: for each quant, stop vllm-qwen38, serve it, record23.sh, stop it; vllm-qwen38 restarted at the end.
cd ~/ai-lab-demo/23 || exit 1
T=$1; shift; SP=
cleanup(){ [ -n "$SP" ] && kill "$SP" 2>/dev/null && wait "$SP" 2>/dev/null; docker start vllm-qwen38; echo "cleanup done $(date)"; }
trap cleanup EXIT; trap 'exit 130' INT TERM
docker stop vllm-qwen38
for q in ${@:-q2 q3 q4 q8}; do
  ./serve.sh $q > server-rec-$q.log 2>&1 & SP=$!
  until curl -sf 127.0.0.1:8092/health >/dev/null; do sleep 5; kill -0 $SP 2>/dev/null || { echo "llama-server died"; exit 1; }; done
  ./termrec/record23.sh $q $T
  kill $SP; wait $SP 2>/dev/null; SP=
done
ls -la rec/*.mp4
