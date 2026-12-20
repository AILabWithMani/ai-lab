import csv
rows = list(csv.DictReader(open("runs.csv")))
rec = rows[240:]   # the dry run wrote the first 240 rows; the recorded run wrote the rest
with open("runs-recorded.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rec)
for s in ["baseline", "select", "isolate", "session", "session-compress", "session-write"]:
    r = [x for x in rec if x["setup"] == s]
    full = [int(x["q"]) for x in r if "window full" in x["got"]]
    kinds = {k: sum(int(x["ok"]) for x in r if x["kind"] == k) for k in ("lookup", "two-hop", "incident")}
    ok = sum(int(x["ok"]) for x in r); read = sum(int(x["read"]) for x in r); peak = max(int(x["peak"]) for x in r)
    sec = sum(float(x["seconds"]) for x in r); calls = sum(int(x["calls"]) for x in r)
    print(f"{s:17s} n={len(r)} ok={ok} read={read:,} peak={peak:,} sec={sec:.0f} calls={calls} full_from={full[:1]} n_full={len(full)} {kinds}")
r = [x for x in rec if x["setup"] == "session"]
print("session correct before the window filled:", sum(int(x["ok"]) for x in r if "window full" not in x["got"]))
