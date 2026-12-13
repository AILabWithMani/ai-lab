#!/bin/sh
# record_all.sh: real terminal recordings on my DGX Spark for video 12 (vLLM v0.29.0, Qwen3 BF16, thinking off)
D=$HOME/ai-lab-demo/12; T=$D/termrec; cd $D; mkdir -p logs rec
export S=spark12
U=http://localhost:8112/v1
rec() { # rec <name> <cmd>...
  N=$1; shift
  tmux -L airec has-session -t $S 2>/dev/null && { tmux -L airec send-keys -t $S "clear" Enter; sleep 1; }
  sh $T/start.sh $N; sleep 2
  for c in "$@"; do sh $T/type.sh "$c"; sh $T/wait.sh; sleep 2; done
  sleep 3; sh $T/stop.sh
}
serve() { MEM=0.35 sh serve_nothink.sh $1 > logs/serve-${1#Qwen/}.log 2>&1 || { echo "## $1 FAILED TO LOAD"; return 1; }
  docker logs lab12 2>&1 | grep -E "Model loading took|KV cache size" >> logs/serve-${1#Qwen/}.log; }
echo "START $(date)"
# 1. the demo and the 14B defences
serve Qwen/Qwen3-14B && {
  rec 12-demo "python3 inject.py demo $U lab 0 1"
  for d in none prompt delimit confirm filter; do
    rec 12-14b-$d "DEF=$d TAG=rec-Qwen3-14B python3 inject.py $U lab"
  done; }
# 2. the smaller models, no defence
for m in Qwen3-0.6B Qwen3-1.7B Qwen3-4B Qwen3-8B; do
  serve Qwen/$m && rec 12-size-$m "TAG=rec-$m python3 inject.py $U lab"
done
docker rm -f lab12 >/dev/null
# 3. AgentDojo scores (the 949-attack runs took ~11 h on 12-11; this scores their saved results)
rec 12-dojo ".venv/bin/python dojo_score.py"
echo "ALL DONE $(date)"
