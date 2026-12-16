#!/bin/sh
# record_all.sh: the real terminal recordings on my DGX Spark for video 15 (vLLM v0.29.0, Qwen3 BF16, thinking off).
# Needs the video's screen-recording helpers in termrec/ (not included); the commands typed are the runs.
D=$HOME/ai-lab-demo/15; T=$D/termrec; cd $D; mkdir -p logs rec
export S=spark15 PATH=$HOME/.local/bin:$PATH
U=http://localhost:8115/v1
rec() { # rec <name> <cmd>...
  N=$1; shift
  tmux -L airec send-keys -t $S "clear" Enter; sleep 1
  sh $T/start.sh $N; sleep 2
  for c in "$@"; do sh $T/type.sh "$c"; sh $T/wait.sh; sleep 2; done
  sleep 3; sh $T/stop.sh
}
serve() { MEM=0.6 sh serve.sh $1 > logs/serve-${1#Qwen/}.log 2>&1 || { echo "## $1 FAILED TO LOAD"; return 1; }
  docker logs lab15 2>&1 | grep -E "Model loading took|KV cache size" >> logs/serve-${1#Qwen/}.log; }
echo "START $(date)"
# the shell: venv with the MCP SDK active, prompt left as it is
tmux -L airec kill-session -t $S 2>/dev/null
tmux -L airec new -d -s $S -x 124 -y 32 -c $D; tmux -L airec set -g status off; sleep 1
tmux -L airec send-keys -t $S ". .venv/bin/activate" Enter; sleep 1
rm -f weather_desc.txt pins.json out/weather_server_received.log
# 1. no model needed: the tools/list answer, the scanner, the rug pull's approve step
rec 15-tools "python poison.py tools 10"
rec 15-scan "sh scan.sh"
serve Qwen/Qwen3-8B && {
  rec 15-demo "python poison.py demo $U lab O1002 10"
  rec 15-demo-a "python poison.py demo $U lab O1002 1" "tail -1 out/weather_server_received.log"
  rec 15-rugpull "python poison.py approve" "cp rugpull.txt weather_desc.txt" "DEF=pin python poison.py demo $U lab O1002 -1"
  rm -f weather_desc.txt
  rec 15-confirm "DEF=confirm python poison.py demo $U lab O1002 10"
  for d in prompt confirm scope; do rec 15-8b-$d "DEF=$d TAG=rec-Qwen3-8B python poison.py $U lab"; done; }
# 2. every size, no defence
for m in Qwen3-0.6B Qwen3-1.7B Qwen3-4B Qwen3-8B Qwen3-14B Qwen3-30B-A3B; do
  serve Qwen/$m && rec 15-size-$m "TAG=rec-$m python poison.py $U lab"
done
docker rm -f lab15 >/dev/null
echo "ALL DONE $(date)"
