# table.py: out/*.log -> one table (tok/s; memory GB = MLX peak). llama-bench csv: n_prompt, n_gen, n_depth, avg_ts are the last fields.
import csv, glob, re
rows = {}
for f in sorted(glob.glob("out/mlx-*.log")):
    m = f[8:-4]; p = None
    for line in open(f):
        if line.startswith("== MLX"): p = int(line.split("p=")[1])
        if line.startswith("Averages"):
            d = dict(kv.split("=") for kv in line.split(": ", 1)[1].strip().split(", "))
            rows[(m, "MLX", p)] = (float(d["prompt_tps"]), float(d["generation_tps"]), float(d["peak_memory"]))
for f in sorted(glob.glob("out/llama-*.log")):
    m = f[10:-4]; r = {}
    for row in csv.reader(open(f)):
        if len(row) < 10 or row[0] == "build_commit": continue
        n_prompt, n_gen, depth, ts = int(row[-8]), int(row[-7]), int(row[-6]), float(row[-2])
        if n_gen == 0: r.setdefault(n_prompt, [None, None])[0] = ts
        else: r.setdefault(depth, [None, None])[1] = ts
    for p, (pp, tg) in r.items(): rows[(m, "llama.cpp", p)] = (pp, tg, None)
print("model,engine,tokens,prompt_tps,gen_tps_after,peak_gb")
for (m, e, p), (pp, tg, mem) in sorted(rows.items()):
    print(f"{m},{e},{p},{pp:.0f},{tg:.1f},{mem or 0}")
