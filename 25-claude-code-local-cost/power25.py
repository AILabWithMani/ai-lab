"""Energy per arm from Prometheus (spark_gpu_power_watts, 5 s): run on the Spark in ~/ai-lab-demo/23.
Window = first run start to last run end of each part-4 arm (3 runs at once, vllm-qwen38 stopped).
Solo-run numbers come from ../24-claude-code-best-model/power/*.csv (nvidia-smi, 1 s)."""
import glob, json, os, urllib.parse, urllib.request


def q(fn, s, e):
    u = "http://localhost:9090/api/v1/query?" + urllib.parse.urlencode(
        dict(query=f"{fn}(spark_gpu_power_watts[{int(e - s)}s])", time=e))
    r = json.load(urllib.request.urlopen(u))["data"]["result"]
    return float(r[0]["value"][1]) if r else 0.0


for a in ["q4p", "cnq4", "oss120", "cnq8"]:
    ws = []
    for f in glob.glob(f"runs/{a}/*/result.json"):
        d = json.load(open(f)); e = os.path.getmtime(f); ws.append((e - d["wall_s"], e, d["passed"]))
    s, e = min(x[0] for x in ws), max(x[1] for x in ws)
    w = q("avg_over_time", s, e); wh = w * (e - s) / 3600; p = sum(x[2] for x in ws)
    print(a, "runs", len(ws), "pass", p, "min", round((e - s) / 60, 1), "avgW", round(w, 1),
          "maxW", round(q("max_over_time", s, e), 1), "Wh", round(wh, 1),
          "Wh/run", round(wh / len(ws), 2), "Wh/pass", round(wh / max(p, 1), 1))
