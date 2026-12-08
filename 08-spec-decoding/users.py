"""users.py: many users at once. For 1, 4, 16 and 64 users, each asks for 256 new tokens at the same moment;
total speed = all new tokens / wall time (standard library only)."""
import json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "http://localhost:8108/v1/chat/completions"

def ask(i):
    body = {"model": "lab", "max_tokens": 256, "ignore_eos": True, "temperature": 0,
            "messages": [{"role": "user", "content": f"Story number {i}: tell me about a lighthouse keeper."}],
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)["usage"]["completion_tokens"]

ask(0)  # warm-up
for n in (1, 4, 16, 64):
    t0 = time.time()
    with ThreadPoolExecutor(n) as pool:
        tokens = sum(pool.map(ask, range(n)))
    dt = time.time() - t0
    print(f"{n:>2} users: {tokens:>6} tokens in {dt:5.1f} s = {tokens / dt:6.1f} tokens/s total, {tokens / dt / n:5.1f} per user")
