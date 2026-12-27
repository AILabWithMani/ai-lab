"""agg23.py: the #23 numbers for results.md. Pass rate, minutes, steps, tool errors per arm; per-task pass grid;
reading/writing speed from llama-server's own timing lines (server-<quant>.log); everyday set."""
import glob, json, re, sys
ARMS = ["claude", "q8", "q4", "q3", "q2"]
SIZE = {"q2": 27.7, "q3": 30.9, "q4": 36.2, "q8": 60.0}

def rows(d, arm): return [json.load(open(p)) for p in sorted(glob.glob(f"{d}/{arm}/*/result.json"))]

def speed(q):
    pe = [0, 0]; ev = [0, 0]
    for l in open(f"server-{q}.log", errors="ignore"):
        m = re.search(r"(prompt eval|\beval) time =\s+([\d.]+) ms /\s+(\d+) tokens", l)
        if m:
            a = pe if m[1] == "prompt eval" else ev
            a[0] += float(m[2]); a[1] += int(m[3])
    f = lambda a: a[1] / a[0] * 1000 if a[0] else 0
    return f(pe), f(ev)

print(f"{'arm':<7}{'GB':>6}{'passed':>9}{'min/task':>10}{'steps':>7}{'toolerr':>8}{'timeouts':>9}{'read t/s':>10}{'write t/s':>10}")
for a in ARMS:
    R = rows("runs", a)
    if not R: continue
    n = len(R); avg = lambda k: sum(r.get(k) or 0 for r in R) / n
    rd, wr = speed(a) if a in SIZE else (0, 0)
    print(f"{a:<7}{SIZE.get(a, 0):>6}{sum(r['passed'] for r in R):>5}/{n:<3}{avg('wall_s')/60:>10.2f}{avg('steps'):>7.0f}"
          f"{avg('tool_errors'):>8.1f}{sum(r['timed_out'] for r in R):>9}{rd:>10.0f}{wr:>10.1f}")
tasks = sorted({r["task"] for a in ARMS for r in rows("runs", a)})
print("\nper task (passes / trials)\n" + f"{'task':<18}" + "".join(f"{a:>8}" for a in ARMS))
for t in tasks:
    cells = []
    for a in ARMS:
        R = [r for r in rows("runs", a) if r["task"] == t]
        cells.append(f"{sum(r['passed'] for r in R)}/{len(R)}" if R else "-")
    print(f"{t:<18}" + "".join(f"{c:>8}" for c in cells))
print("\nsaid done but failed:", {a: sum(r["agent_says_done"] and not r["passed"] for r in rows("runs", a)) for a in ARMS})
E = {a: rows("runs-everyday", a) for a in ARMS}
if any(E.values()):
    print("everyday set:", {a: f"{sum(r['passed'] for r in R)}/{len(R)} {sum(r['wall_s'] for r in R)/len(R)/60:.2f} min" for a, R in E.items() if R})
