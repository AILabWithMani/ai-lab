#!/bin/bash
cd ~/ai-lab-demo/21; T=termrec; export S=demo21
take(){ name=$1; shift; sh $T/start.sh "$name"; for c in "$@"; do sh $T/type.sh "$c"; sh $T/wait.sh; done; sleep 3; sh $T/stop.sh; echo "done $name $(date +%T)"; }
off(){ tmux -L airec send-keys -t $S "$1" Enter; sleep ${2:-3}; }
tmux -L airec kill-session -t $S 2>/dev/null; tmux -L airec new -d -s $S -x 124 -y 32 -c ~/ai-lab-demo/21; tmux -L airec set -g status off; sleep 1
off "export CLAUDE_CONFIG_DIR=~/ai-lab-demo/21/cc-home-local CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"; off clear
take cc-t10-nothink "cd t10-nothink" "export ANTHROPIC_BASE_URL=http://127.0.0.1:8092" "export ANTHROPIC_AUTH_TOKEN=local" "export ANTHROPIC_API_KEY=\"\"" \
  "time claude --model qwen4-35b-a3b --dangerously-skip-permissions -p \"\$(cat ../task10.txt)\"" \
  "cp ../hidden/t10_receipt.py hidden_t10.py && python3 -m pytest -q hidden_t10.py"
echo ALLDONE
