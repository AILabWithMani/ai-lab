"""speed.py: how fast the served model writes. One user, 512 new tokens, 3 runs (standard library only).

Decode speed = tokens after the first one / time after the first one, so the prompt's prefill is not counted."""
import json, statistics, time, urllib.request

URL = "http://localhost:8105/v1/chat/completions"


def run():
    body = {"model": "qwen3-8b", "max_tokens": 512, "ignore_eos": True, "temperature": 0, "stream": True,
            "messages": [{"role": "user", "content": "Tell me a long story about a lighthouse keeper."}],
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0, times = time.time(), []
    with urllib.request.urlopen(req) as r:
        for line in r:
            if line.startswith(b"data: {") and json.loads(line[6:])["choices"][0]["delta"].get("content"):
                times.append(time.time())
    return times[0] - t0, (len(times) - 1) / (times[-1] - times[0])


speeds = []
for i in range(3):
    ttft, tps = run()
    speeds.append(tps)
    print(f"run {i + 1}: first token {ttft * 1000:.0f} ms, then {tps:.1f} tokens/s")
print(f"decode speed (median of 3): {statistics.median(speeds):.1f} tokens/s")
