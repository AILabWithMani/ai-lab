#!/bin/bash
# record22.sh: AI Lab #22, task 7 typed into real shells on both boxes at the same moment, each screen-recorded.
# Spark: local tmux shell. Mac: tmux shell on the Spark holding an SSH session into the Mac (agent forwarded from WSL).
cd ~/ai-lab-demo/22
T07=$(python3 -c "import json;print([t['prompt'] for t in json.load(open('tasks.json')) if t['id']=='t07_codes'][0])")
L1="export ANTHROPIC_BASE_URL=http://127.0.0.1:8092"; L2="export ANTHROPIC_AUTH_TOKEN=local"; L3='export ANTHROPIC_API_KEY=""'
RUN="claude --model qwen4-35b-a3b --dangerously-skip-permissions -p \"$T07\""
TEST="cp ../hidden/t07_codes.py hidden_t07.py && python3 -m pytest -q hidden_t07.py"
k(){ tmux -L airec send-keys -t $1 "$2" Enter; }
for s in spark22 mac22; do tmux -L airec kill-session -t $s 2>/dev/null; done
tmux -L airec new -d -s spark22 -x 124 -y 32 -c ~/ai-lab-demo/22
tmux -L airec new -d -s mac22 -x 124 -y 32 "SSH_AUTH_SOCK=$SSH_AUTH_SOCK ssh -t -o StrictHostKeyChecking=accept-new mani@192.168.1.65"
tmux -L airec set -g status off; sleep 4
# off camera: clean Claude Code settings (as run.py does), test venv on the Mac
k spark22 "export CLAUDE_CONFIG_DIR=~/ai-lab-demo/22/cc-home-local CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"
k mac22 "cd ~/ai-lab-demo/22 && source .venv/bin/activate && export CLAUDE_CONFIG_DIR=~/ai-lab-demo/22/cc-home-local CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"
sleep 2; k spark22 clear; k mac22 clear; sleep 1
rec(){ docker rm -f termrec-$1 >/dev/null 2>&1; docker run -d --name termrec-$1 -e LANG=C.UTF-8 -e LC_ALL=C.UTF-8 --user 1000:1000 -e HOME=/tmp \
  -v /tmp/tmux-1000:/tmp/tmux-1000 -v $PWD/rec:/out termrec sh -c "
  Xvfb :$2 -screen 0 1920x1080x24 -nolisten tcp & sleep 1
  DISPLAY=:$2 xterm -geometry 124x32+0+0 -fa \"IBM Plex Mono\" -fs 18 -u8 -bg \"#16191d\" -fg \"#e8e4da\" -b 24 +sb -e tmux -L airec attach -t $1 & sleep 2
  exec ffmpeg -hide_banner -loglevel error -f x11grab -draw_mouse 0 -framerate 30 -video_size 1920x1080 -i :$2 -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -y /out/$3.mp4" >/dev/null; }
rec spark22 98 t07-spark; rec mac22 97 t07-mac; sleep 4
typ(){ for s in spark22 mac22; do tmux -L airec send-keys -t $s -l "$1"; done; sleep 0.6; for s in spark22 mac22; do tmux -L airec send-keys -t $s Enter; done; sleep 1.2; }
k spark22 "cd t07-spark"; k mac22 "cd t07-mac"; sleep 1.5
typ "$L1"; typ "$L2"; typ "$L3"; typ "$RUN"
idle(){ for i in $(seq 1 900); do sleep 1; tmux -L airec capture-pane -p -t $1 | tail -3 | grep -qE '(\$|%) *$' && { echo "$1 done $(date +%T)"; return; }; done; }
idle spark22 & idle mac22 & wait
typ "$TEST"; sleep 5
docker stop -t 10 termrec-spark22 termrec-mac22 >/dev/null; docker rm termrec-spark22 termrec-mac22 >/dev/null
ls -la rec/
