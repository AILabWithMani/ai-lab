"""Context rot test: one fact hidden in a growing pile of similar notes. Does Qwen3-8B still find it?

Each note is a line like "Service orion-billing: port 7412, team Atlas, region eu-west." The question asks about one
service (lookup) or needs two notes (hop: the team that owns the service on a port, then that team's on-call person).
The context is filled to SIZE tokens (counted with the model's own tokenizer), the needed note sits at DEPTH (0 = top,
1 = bottom). Greedy decoding, thinking off. Prints one line per cell and writes results.csv.

usage: rot.py [trials] [sizes...]   e.g. rot.py 30 1000 4000 8000 16000 32000"""
import csv, json, random, sys, time, urllib.request

URL = "http://127.0.0.1:8091"
WORDS = ["orion", "atlas", "nova", "zephyr", "lumen", "vega", "ember", "quartz", "delta", "sable", "talon", "cobalt",
         "aurora", "basalt", "cedar", "drift", "falcon", "garnet", "harbor", "iris", "juno", "kestrel", "lynx", "maple"]
ROLES = ["billing", "search", "auth", "ledger", "mailer", "cache", "gateway", "reports", "upload", "metrics", "pricing", "chat"]
TEAMS = ["Atlas", "Borealis", "Cirrus", "Dune", "Echo", "Fjord", "Glacier", "Helix", "Ion", "Jade", "Krypton", "Lotus"]
PEOPLE = ["Priya", "Tomas", "Aiko", "Lena", "Omar", "Grace", "Mateo", "Sofia", "Ravi", "Nadia", "Chen", "Elif"]
REGIONS = ["eu-west", "us-east", "ap-south", "us-west", "eu-north"]


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))


def ntok(text):
    return len(post("/tokenize", {"content": text})["tokens"])


def notes(rng, n):
    """n distinct services with random port, team and region; team -> on-call person"""
    names = rng.sample([f"{w}-{r}-{k}" for w in WORDS for r in ROLES for k in range(1, 10)], n)
    ports = rng.sample(range(2000, 9999), n)
    svc = [dict(name=s, port=p, team=rng.choice(TEAMS), region=rng.choice(REGIONS)) for s, p in zip(names, ports)]
    oncall = {t: rng.choice(PEOPLE) for t in TEAMS}
    return svc, oncall


def line(s):
    return f"Service {s['name']}: port {s['port']}, team {s['team']}, region {s['region']}."


def build(rng, size, depth, kind):
    svc, oncall = notes(rng, 2400)
    target = svc[0]
    if kind == "lookup":
        needed = [line(target)]
        q, a = f"Which port does service {target['name']} use? Answer with the number only.", str(target["port"])
    else:   # hop: port -> team -> on-call; the team note says who is on call, other teams' notes are distractors
        needed = [line(target), f"Team {target['team']} on-call this week: {oncall[target['team']]}."]
        q = (f"Who is on call this week for the team that owns the service on port {target['port']}? "
             "Answer with the name only.")
        a = oncall[target["team"]]
    filler = [line(s) for s in svc[1:]] + [f"Team {t} on-call this week: {p}." for t, p in oncall.items() if t != target["team"]]
    rng.shuffle(filler)
    budget = size - ntok("\n".join(needed)) - 60
    body, used = [], 0
    for f in filler:               # take filler lines until the token budget is spent (approx 18 tokens a line)
        if used >= budget: break
        body.append(f); used += 18
    while ntok("\n".join(body)) > budget: body.pop()
    for k, n in enumerate(needed):  # the needed notes go at DEPTH (the second one a little after the first)
        at = min(len(body), int(len(body) * depth) + k * max(1, len(body) // 7))
        body.insert(at, n)
    ctx = "Project notes:\n" + "\n".join(body)
    return ctx, q, a


def ask(ctx, q):
    r = post("/v1/chat/completions", {"messages": [{"role": "system", "content": ctx},
                                                    {"role": "user", "content": q + " /no_think"}],
                                       "temperature": 0, "max_tokens": 24})
    t = r["choices"][0]["message"]["content"]
    return t.split("</think>")[-1].strip(), r["usage"]["prompt_tokens"]


def main():
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    sizes = [int(x) for x in sys.argv[2:]] or [1000, 4000, 8000, 16000, 32000]
    rows = []
    for kind in ("lookup", "hop"):
        for size in sizes:
            for depth in (0.1, 0.5, 0.9):
                ok, t0, toks = 0, time.time(), 0
                for i in range(trials):
                    rng = random.Random(f"{kind}-{size}-{depth}-{i}")
                    ctx, q, a = build(rng, size, depth, kind)
                    got, toks = ask(ctx, q)
                    hit = a.lower() in got.lower()
                    ok += hit
                    rows.append(dict(kind=kind, size=size, depth=depth, trial=i, prompt_tokens=toks, answer=a, got=got, ok=int(hit)))
                print(f"{kind:6s} context {toks:6d} tokens  answer at {int(depth*100):3d}%  correct {ok:3d}/{trials}"
                      f"  ({time.time()-t0:.0f} s)", flush=True)
    with open("results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
