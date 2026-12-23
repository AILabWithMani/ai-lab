#!/bin/bash
# record_all.sh: video 21 takes, typed into real Spark shells (tmux), each recorded to rec/<name>.mp4
cd ~/ai-lab-demo/21; T=termrec
take(){ name=$1; shift; sh $T/start.sh "$name"; for c in "$@"; do sh $T/type.sh "$c"; sh $T/wait.sh; done; sleep 3; sh $T/stop.sh; echo "done $name $(date +%T)"; }
off(){ tmux -L airec send-keys -t $S "$1" Enter; sleep ${2:-3}; }
fresh(){ tmux -L airec kill-session -t $S 2>/dev/null; tmux -L airec new -d -s $S -x 124 -y 32 -c ~/ai-lab-demo/21; tmux -L airec set -g status off; sleep 1
         off "export CLAUDE_CONFIG_DIR=~/ai-lab-demo/21/cc-home-$1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"; off clear; }   # clean Claude Code settings, as in run.py (off camera)
T07="Add discount codes to the cart: Cart.apply_code(code) uses prices.CODES. Codes are case-insensitive and surrounding spaces are ignored. An unknown code raises ValueError. Applying a second code replaces the first. The discount applies to the subtotal before tax, so total() is the discounted subtotal plus tax on it, rounded to cents."
L1="export ANTHROPIC_BASE_URL=http://127.0.0.1:8092"; L2="export ANTHROPIC_AUTH_TOKEN=local"; L3='export ANTHROPIC_API_KEY=""'

export S=demo21; fresh local
take cc-connect "cd connect" "$L1" "$L2" "$L3" 'claude --model qwen4-35b-a3b -p "What does this project do? Answer in 3 sentences."'

export S=demo21; fresh local
take cc-t07-local "cd t07-local" "$L1" "$L2" "$L3" "claude --model qwen4-35b-a3b --dangerously-skip-permissions -p \"$T07\"" \
     "cp ../hidden/t07_codes.py hidden_t07.py && python3 -m pytest -q hidden_t07.py"

export S=demo21c; fresh claude
take cc-t07-claude "cd t07-claude" "claude --dangerously-skip-permissions -p \"$T07\"" \
     "cp ../hidden/t07_codes.py hidden_t07.py && python3 -m pytest -q hidden_t07.py"
echo ALLDONE
