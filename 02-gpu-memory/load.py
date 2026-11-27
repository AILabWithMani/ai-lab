#!/usr/bin/env python3
"""Send N long requests at once to a vLLM server and watch its KV cache fill, every 2 seconds.

    python3 load.py --users 16 --prompt 20000 --out 300 --url http://localhost:8100

Each prompt starts with its own number, so prefix caching can't share them. Standard library only.
"""
import argparse, json, re, threading, time, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://localhost:8100")
ap.add_argument("--users", type=int, default=16)
ap.add_argument("--prompt", type=int, default=20000, help="approximate prompt tokens per request")
ap.add_argument("--out", type=int, default=300, help="tokens to generate per request")
a = ap.parse_args()

def post(i):
    body = {"model": "Qwen/Qwen3-8B", "prompt": f"Request {i}. " + "hello " * a.prompt,
            "max_tokens": a.out, "ignore_eos": True}
    req = urllib.request.Request(a.url + "/v1/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=3600).read()

def metric(text, name):
    m = re.search(rf"^vllm:{name}\{{[^}}]*\}} ([0-9.e+]+)", text, re.M)
    return float(m.group(1)) if m else 0.0

threads = [threading.Thread(target=post, args=(i,)) for i in range(a.users)]
print(f"sending {a.users} requests of ~{a.prompt:,} tokens each, at the same time")
t0 = time.time()
for t in threads:
    t.start()
while any(t.is_alive() for t in threads):
    m = urllib.request.urlopen(a.url + "/metrics").read().decode()
    print(f"{time.time()-t0:5.0f}s  running {metric(m, 'num_requests_running'):3.0f}  "
          f"waiting {metric(m, 'num_requests_waiting'):3.0f}  "
          f"KV cache {metric(m, 'kv_cache_usage_perc')*100:5.1f}%  "
          f"preempted {metric(m, 'num_preemptions_total'):3.0f}", flush=True)
    time.sleep(2)
print(f"all {a.users} done in {time.time()-t0:.0f}s")
