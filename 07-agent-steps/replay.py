"""replay.py: sends each saved step's exact input again and asks for one token only,
so the time is the time to the first token (reading the input = prefill). Run it once per server setting."""
import json
from lab import ask

print("step   input  cached  first token")
for step, msgs in enumerate(json.load(open("steps.json")), 1):
    _, n, cached, dt = ask(msgs, 1)
    print(f"{step:4d} {n:7,} {cached:7,} {dt*1000:8.0f} ms", flush=True)
