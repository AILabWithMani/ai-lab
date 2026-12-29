#!/bin/bash
# record24.sh <arm> <task>: AI Lab #24/#25 (copy of record23.sh, model name per arm). The task typed into a real shell and screen-recorded, with that quant
# already served on :8092 (rec.sh does the serving). Output: rec/<task>-<quant>.mp4. Prompt shown with cat, then
# passed by file (the prompts hold quotes and backticks a typed string would mangle).
cd ~/ai-lab-demo/23 || exit 1
q=$1; T=$2; S=rec24; W=rec/$T-$q
mkdir -p rec; rm -rf $W; cp -r project $W; rm -rf $W/.pytest_cache
[ -f setup/$T.patch ] && (cd $W && git apply ../../setup/$T.patch)
(cd $W && git init -q && git add -A && git -c user.name=lab -c user.email=lab@local commit -qm start)
.venv/bin/python -c "import json,sys;print([t['prompt'] for t in json.load(open('tasks.json')) if t['id']=='$T'][0])" > $W/task.txt
L1="export ANTHROPIC_BASE_URL=http://127.0.0.1:8092"; L2="export ANTHROPIC_AUTH_TOKEN=local"; L3='export ANTHROPIC_API_KEY=""'
L4="export CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536"
M=$(.venv/bin/python -c "import run;print(run.ALIAS.get('$q','qwen4-35b-a3b'))")
RUN='claude --model '$M' --dangerously-skip-permissions -p "$(cat task.txt)"'
TEST="cp ../../hidden/$T.py hidden_test.py && python -m pytest -q -p no:cacheprovider hidden_test.py | tail -n 15"
k(){ tmux -L airec send-keys -t $S "$1" Enter; }
tmux -L airec kill-session -t $S 2>/dev/null
tmux -L airec new -d -s $S -x 124 -y 32 -c ~/ai-lab-demo/23/$W
tmux -L airec set -g status off; sleep 3
k "export CLAUDE_CONFIG_DIR=~/ai-lab-demo/23/cc-home-local CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 PATH=~/ai-lab-demo/23/.venv/bin:\$PATH"
sleep 1; k clear; sleep 1
docker rm -f termrec-$S >/dev/null 2>&1
docker run -d --name termrec-$S -e LANG=C.UTF-8 -e LC_ALL=C.UTF-8 --user 1000:1000 -e HOME=/tmp \
  -v /tmp/tmux-1000:/tmp/tmux-1000 -v $PWD/rec:/out termrec sh -c "
  Xvfb :96 -screen 0 1920x1080x24 -nolisten tcp & sleep 1
  DISPLAY=:96 xterm -geometry 124x32+0+0 -fa \"IBM Plex Mono\" -fs 18 -u8 -bg \"#16191d\" -fg \"#e8e4da\" -b 24 +sb -e tmux -L airec attach -t $S & sleep 2
  exec ffmpeg -hide_banner -loglevel error -f x11grab -draw_mouse 0 -framerate 30 -video_size 1920x1080 -i :96 -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -y /out/$T-$q.mp4" >/dev/null
sleep 4
typ(){ tmux -L airec send-keys -t $S -l "$1"; sleep 0.6; tmux -L airec send-keys -t $S Enter; sleep 1.2; }
typ "head -c 400 task.txt; echo ..."; typ "$L1"; typ "$L2"; typ "$L3"; typ "$L4"; typ "$RUN"
t0=$(date +%s)
for i in $(seq 1 3600); do sleep 1; tmux -L airec capture-pane -p -t $S | tail -3 | grep -qE '\$ *$' && break; done
echo "$q $T agent finished after $(( $(date +%s) - t0 )) s"
typ "$TEST"; sleep 20
docker stop -t 10 termrec-$S >/dev/null; docker rm termrec-$S >/dev/null
tmux -L airec kill-session -t $S
