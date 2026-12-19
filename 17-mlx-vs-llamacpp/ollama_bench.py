# ollama_bench.py MODEL [WORDS]: a ~4K-token prompt through the Ollama API, 3 timed trials after a warm-up.
# Each prompt is different (trial number + time), so Ollama's conversation cache can't skip the reading.
import json, sys, time, urllib.request
m = sys.argv[1]; words = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
body = " ".join(f"item{i} is a GPU fact." for i in range(words // 5))
for t in range(4):
    req = {"model": m, "prompt": f"Trial {t} {time.time()}. {body}\nSummarise in one line.", "stream": False,
           "think": False, "options": {"num_ctx": 8192, "num_predict": 128, "temperature": 0}}
    r = json.load(urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:11555/api/generate", json.dumps(req).encode(), {"Content-Type": "application/json"})))
    if t == 0: continue  # warm-up: loads the model
    pp = r["prompt_eval_count"] / r["prompt_eval_duration"] * 1e9
    tg = r["eval_count"] / r["eval_duration"] * 1e9
    print(f"{m} trial {t}: prompt {r['prompt_eval_count']} tok at {pp:.0f} tok/s, wrote {r['eval_count']} at {tg:.1f} tok/s")
