#!/bin/bash
# q8 trial-3 runs that overlapped the #22 Shorts render (2026-12-26 14:33-15:45 UTC): redo them for clean timing.
cd ~/ai-lab-demo/23 || exit 1
mkdir -p runs-overlapped
for t in t04_rename t05_trace t06_perf t07_transaction; do mv runs/q8/$t-3 runs-overlapped/q8-$t-3 2>/dev/null; done
./arm.sh q8 3
echo RERUN DONE $(date)
