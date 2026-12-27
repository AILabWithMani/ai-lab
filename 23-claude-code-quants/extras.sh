#!/bin/bash
# After matrix.sh: everyday set (video 21's tasks) x1 per quant. Same stop/serve/restart as arm.sh.
cd ~/ai-lab-demo/23 || exit 1
for q in q2 q3 q4 q8; do TASKSET=everyday ./arm.sh $q 1; done
TASKSET=everyday .venv/bin/python run.py score
echo EXTRAS DONE $(date)
