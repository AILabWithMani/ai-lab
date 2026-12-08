"""speed.py <mode>: how fast the served model writes for one user, per kind of prompt. 512 new tokens, temperature 0.
Speed = tokens after the first one / time after the first one (prefill not counted). With speculative decoding,
also how many of the draft tokens the big model accepted (from vLLM's own /metrics). Answers go to out/<mode>/."""
import json, os, re, sys, time, urllib.request

BASE = "http://localhost:8108"
PROMPTS = {
    "story": "Tell me a long story about a lighthouse keeper.",
    "code": "Write a Python module that implements a binary search tree with insert, delete, search and in-order traversal, with docstrings.",
    "maths": "Solve step by step: a train leaves at 9:40 at 72 km/h, a second at 10:15 at 96 km/h on the same track. When and where does the second catch the first?",
}

def counters():
    m = urllib.request.urlopen(BASE + "/metrics").read().decode()
    get = lambda k: sum(float(v) for v in re.findall(rf"^vllm:spec_decode_num_{k}_total{{.*}} (\S+)", m, re.M))
    return get("draft_tokens"), get("accepted_tokens")

def run(prompt, max_tokens=512):
    body = {"model": "lab", "max_tokens": max_tokens, "ignore_eos": True, "temperature": 0, "stream": True,
            "stream_options": {"include_usage": True}, "messages": [{"role": "user", "content": prompt}],
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(BASE + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0, first, text, n = time.time(), None, "", 0
    with urllib.request.urlopen(req) as r:
        for line in r:
            if not line.startswith(b"data: {"): continue
            d = json.loads(line[6:])
            if d.get("usage"): n = d["usage"]["completion_tokens"]
            if d["choices"] and d["choices"][0]["delta"].get("content"):
                first = first or time.time(); text += d["choices"][0]["delta"]["content"]
    return first - t0, (n - 1) / (time.time() - first), text

mode = sys.argv[1] if len(sys.argv) > 1 else "run"
os.makedirs(f"out/{mode}", exist_ok=True)
print("warm-up: one full answer first, not counted"); run(PROMPTS["story"])  # the first long request after start pays one-off setup costs
for name, prompt in PROMPTS.items():
    d0, a0 = counters()
    ttft, tps, text = run(prompt)
    d1, a1 = counters()
    open(f"out/{mode}/{name}.txt", "w").write(text)
    acc = f", {a1 - a0:.0f} of {d1 - d0:.0f} draft tokens accepted ({(a1 - a0) / (d1 - d0):.0%})" if d1 > d0 else ""
    print(f"{name:>6}: first token {ttft * 1000:.0f} ms, then {tps:.1f} tokens/s{acc}")
