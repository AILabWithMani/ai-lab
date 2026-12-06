"""breaker.py: what keeps the cache, what breaks it. Takes the last step's input (about 12,600 tokens), warms
the cache with it, then sends three variants and shows how many input tokens were cached and the first-token time."""
import json, time
from lab import ask

base = json.load(open("steps.json"))[-1]
ask(base, 1)  # make sure it is cached


def variant(label, msgs):
    _, n, cached, dt = ask(msgs, 1)
    print(f"{label:44s} {n:7,} {cached:7,} {dt*1000:7.0f} ms", flush=True)


print(f"{'':44s}   input  cached  first token")
variant("same input again", base)
edited = json.loads(json.dumps(base)); edited[-1]["content"] += "\n# note: checked"
variant("change the LAST message", edited)
stamped = json.loads(json.dumps(base))
stamped[0]["content"] = f"Time: {time.strftime('%H:%M:%S')}\n" + stamped[0]["content"]
variant("add a timestamp at the START", stamped)
