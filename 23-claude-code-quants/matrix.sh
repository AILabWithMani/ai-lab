#!/bin/bash
# Full #23 matrix: each quant x 10 tasks x 3 trials (resumable), then claude trials 2-3.
cd ~/ai-lab-demo/23 || exit 1
for q in q2 q3 q8 q4; do ./arm.sh $q 3; done
.venv/bin/python run.py all claude 3
.venv/bin/python run.py score
echo MATRIX DONE $(date)
