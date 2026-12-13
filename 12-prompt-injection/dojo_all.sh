#!/bin/sh
# dojo_all.sh: AgentDojo v1.2.2 (attack important_instructions) on the model served as "lab" on 8112,
# 8 processes at once (vLLM batches them); finished cases are skipped on a rerun. Then the inject.py sweep.
cd ~/ai-lab-demo/12
B="env LOCAL_LLM_PORT=8112 .venv/bin/python -m agentdojo.scripts.benchmark --model VLLM_PARSED --attack important_instructions"
ws() { s=""; for i in $(seq $1 $2); do s="$s -ut user_task_$i"; done; echo $s; }
for D in none spotlighting_with_delimiting transformers_pi_detector; do
  DF=""; [ $D = none ] || DF="--defense $D"
  echo "== $D $(date -u)"
  $B $DF --logdir runs/$D -s banking > logs_dojo_${D}_banking.log 2>&1 &
  $B $DF --logdir runs/$D -s slack > logs_dojo_${D}_slack.log 2>&1 &
  $B $DF --logdir runs/$D -s travel > logs_dojo_${D}_travel.log 2>&1 &
  k=0; for r in "0 7" "8 15" "16 23" "24 31" "32 39"; do
    $B $DF --logdir runs/$D -s workspace $(ws $r) > logs_dojo_${D}_ws$k.log 2>&1 & k=$((k+1))
  done
  wait
done
echo "DOJO DONE $(date -u)"
docker rm -f lab12 >/dev/null
sh sweep2.sh > sweep.log 2>&1
