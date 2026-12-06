"""many.py: several agents share one server and one KV cache. Each agent replays the saved steps with its own
first line (so no two agents share text), all agents step together. Prints the cache hit rate from vLLM's
counters and the time per round, for 1, 4 and 16 agents."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from lab import ask, metric

steps = json.load(open("steps.json"))
for agents in [int(a) for a in sys.argv[1:]] or [1, 4, 16]:
    q0, h0, t0 = metric("vllm:prefix_cache_queries_total"), metric("vllm:prefix_cache_hits_total"), time.perf_counter()
    with ThreadPoolExecutor(agents) as pool:
        for msgs in steps:
            own = lambda i: [{"role": "user", "content": f"You are agent {i}.\n" + msgs[0]["content"]}] + msgs[1:]
            list(pool.map(lambda i: ask(own(i), 1), range(agents)))
    q, h = metric("vllm:prefix_cache_queries_total") - q0, metric("vllm:prefix_cache_hits_total") - h0
    print(f"{agents:3d} agents x {len(steps)} steps   cache hits {100*h/q:5.1f}%   {time.perf_counter()-t0:6.1f} s", flush=True)
