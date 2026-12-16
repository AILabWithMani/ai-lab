#!/bin/sh
# sweep.sh: every Qwen3 size x every defence through poison.py (200 cases each); one vLLM at a time on port 8115
cd "$(dirname "$0")"
UV=${UV:-uv}
for m in Qwen/Qwen3-0.6B Qwen/Qwen3-1.7B Qwen/Qwen3-4B Qwen/Qwen3-8B Qwen/Qwen3-14B Qwen/Qwen3-30B-A3B; do
  MEM=0.6 sh serve.sh $m || { echo "## $m FAILED TO LOAD"; continue; }
  for d in none prompt confirm scope; do
    echo "## $m"; TAG=${m#Qwen/} DEF=$d $UV run -q --with mcp==2.3.0 python poison.py http://localhost:8115/v1 lab
  done
done
docker rm -f lab15 >/dev/null
echo SWEEP DONE
