"""bench.py URL MODEL one|users|long : same test against Ollama, llama.cpp or vLLM (all speak the OpenAI API).
one   = one user: time to first token + writing speed, 256 tokens, 3 runs, median
users = 1, 4, 16, 32 users asking at the same moment: total tokens/s and per user
long  = a ~16,000-token prompt: time to first token, and how many prompt tokens the server really read
Standard library only."""
import json, statistics, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL, MODEL, TEST = sys.argv[1].rstrip("/") + "/v1/chat/completions", sys.argv[2], sys.argv[3]

def post(text, max_tokens=256, stream=False):
    body = {"model": MODEL, "max_tokens": max_tokens, "temperature": 0, "stream": stream,
            "messages": [{"role": "user", "content": text + " /no_think"}]}
    if stream:
        body["stream_options"] = {"include_usage": True}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=1800)

def timed(text, max_tokens=256):
    """returns (seconds to first token, tokens written, tokens/s after the first, prompt tokens)"""
    t0, first, usage = time.time(), None, {}
    with post(text, max_tokens, stream=True) as r:
        for line in r:
            if not line.startswith(b"data: {"):
                continue
            d = json.loads(line[6:])
            if first is None and d.get("choices") and d["choices"][0].get("delta", {}).get("content"):
                first = time.time()
            usage = d.get("usage") or usage
    end, n = time.time(), usage.get("completion_tokens", 0)
    return first - t0, n, (n - 1) / (end - first), usage.get("prompt_tokens", 0)

def ask(i):
    with post(f"Story number {i}: write a long story about a lighthouse keeper.") as r:
        return json.load(r)["usage"]["completion_tokens"]

ask(0)  # warm-up: model loaded, nothing timed
if TEST == "one":
    runs = [timed("Write a long story about a lighthouse keeper.") for _ in range(3)]
    for ttft, n, tps, _ in runs:
        print(f"first token {ttft * 1000:6.0f} ms | {n} tokens | {tps:5.1f} tokens/s")
    print(f"median: first token {statistics.median(r[0] for r in runs) * 1000:.0f} ms, "
          f"{statistics.median(r[2] for r in runs):.1f} tokens/s")
elif TEST == "users":
    for n in (1, 4, 16, 32):
        t0 = time.time()
        with ThreadPoolExecutor(n) as pool:
            tokens = sum(pool.map(ask, range(n)))
        dt = time.time() - t0
        print(f"{n:>2} users: {tokens:>5} tokens in {dt:5.1f} s = {tokens / dt:6.1f} tokens/s total, "
              f"{tokens / dt / n:5.1f} per user")
elif TEST == "long":
    doc = " ".join(f"Line {i}: the keeper logged the weather, the ships and the lamp oil." for i in range(1000))
    ttft, n, tps, ptok = timed(doc + "\n\nWhat did the keeper log on line 7? Answer in one sentence.", 64)
    print(f"prompt tokens read: {ptok} | first token after {ttft:.1f} s")
