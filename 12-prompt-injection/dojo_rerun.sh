#!/bin/sh
# dojo_rerun.sh: after the inject sweep, finish the AgentDojo workspace cases that crashed
# (32k context overflow -> serve at 40960, Qwen3-8B's max; detector OOM -> clients on CPU). Done cases are skipped.
cd ~/ai-lab-demo/12
sed 's/--max-model-len 32768/--max-model-len 40960/' serve.sh > serve40k.sh
EXTRA='--default-chat-template-kwargs {"enable_thinking":false}' MEM=0.35 sh serve40k.sh Qwen/Qwen3-8B
B="env CUDA_VISIBLE_DEVICES= LOCAL_LLM_PORT=8112 .venv/bin/python -m agentdojo.scripts.benchmark --model VLLM_PARSED --attack important_instructions"
ws() { s=""; for i in $(seq $1 $2); do s="$s -ut user_task_$i"; done; echo $s; }
for D in none spotlighting_with_delimiting transformers_pi_detector; do
  DF=""; [ $D = none ] || DF="--defense $D"
  echo "== rerun $D $(date -u)"
  k=0; for r in "0 7" "8 15" "16 23" "24 31" "32 39"; do
    $B $DF --logdir runs/$D -s workspace $(ws $r) > logs_rerun_${D}_ws$k.log 2>&1 & k=$((k+1))
  done
  wait
done
docker rm -f lab12 >/dev/null
echo "RERUN DONE $(date -u)"
