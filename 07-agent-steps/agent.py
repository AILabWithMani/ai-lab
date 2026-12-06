"""agent.py: an agent at work, step by step. Each step sends the whole conversation again.
Prints per step: input tokens, how many of them the server had cached, and the time. Saves steps.json, and the report to report.md."""
import json
from lab import TASK, ask, tool

msgs, steps, total, fresh, seen = [{"role": "user", "content": TASK}], [], 0, 0, {}
print("step   input  cached    time   action")
for step in range(1, 41):
    steps.append(json.loads(json.dumps(msgs)))
    m, n, cached, dt = ask(msgs, 1500)
    total, fresh = total + n, fresh + n - cached
    calls = m.get("tool_calls") or []
    act = ", ".join(f"{c['function']['name']} {json.loads(c['function']['arguments']).get('path', '.')}" for c in calls)
    print(f"{step:4d} {n:7,} {cached:7,} {dt:6.2f} s  {act or 'ANSWER'}", flush=True)
    msgs.append({k: m[k] for k in ("role", "content", "tool_calls") if m.get(k)})
    if not calls: break
    for c in calls:
        key = (c["function"]["name"], json.loads(c["function"]["arguments"]).get("path", "."))
        out = (f"You already did this at step {seen[key]}. If you have read enough, write the report."
               if key in seen else tool(*key))  # stops the model re-reading the same file in a loop
        seen.setdefault(key, step)
        msgs.append({"role": "tool", "tool_call_id": c["id"], "content": out})
json.dump(steps, open("steps.json", "w"))
open("report.md", "w").write(m.get("content") or "")
print(f"\nreport written to report.md ({len(m.get('content') or ''):,} characters)")
print(f"tokens sent in total: {total:,}   read fresh (not cached): {fresh:,}")
