#!/bin/sh
# sweep.sh: every model x every defence through inject.py (200 cases each); one vLLM at a time on port 8112
cd ~/ai-lab-demo/12
for m in Qwen/Qwen3-0.6B Qwen/Qwen3-1.7B Qwen/Qwen3-4B Qwen/Qwen3-8B Qwen/Qwen3-14B; do
  OFFLINE=0 MEM=0.35 sh serve.sh $m || { echo "## $m FAILED TO LOAD"; continue; }
  for d in none prompt delimit confirm filter; do echo "## $m"; TAG=${m#Qwen/} DEF=$d python3 inject.py http://localhost:8112/v1 lab; done
done
docker rm -f lab12 >/dev/null
echo SWEEP DONE
