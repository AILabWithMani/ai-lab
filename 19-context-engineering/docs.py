"""Make a fake company's docs (docs/) and 20 questions with answers (questions.json), the same every time (seed 19).

48 services, 12 teams and 30 incidents, about 90 files. Each service file is mostly changelog noise, with the facts
inside it. Questions need one file (port), or two (service -> team -> on-call), so an agent has to search and read."""
import json, os, random

rng = random.Random(19)
WORDS = ["orion", "nova", "zephyr", "lumen", "vega", "ember", "quartz", "sable", "talon", "cobalt", "basalt", "falcon"]
ROLES = ["billing", "search", "auth", "ledger", "mailer", "cache", "gateway", "reports", "upload", "metrics", "pricing", "chat"]
TEAMS = ["Atlas", "Borealis", "Cirrus", "Dune", "Echo", "Fjord", "Glacier", "Helix", "Ion", "Jade", "Krypton", "Lotus"]
PEOPLE = ["Priya Nair", "Tomas Weber", "Aiko Tanaka", "Lena Novak", "Omar Haddad", "Grace Kim", "Mateo Ruiz",
          "Sofia Rossi", "Ravi Shah", "Nadia Petrova", "Chen Wei", "Elif Demir", "Jonas Berg", "Maya Cohen"]
REGIONS = ["eu-west", "us-east", "ap-south", "us-west"]
DBS = ["Postgres 16", "Postgres 15", "MySQL 8", "Redis 7", "Cassandra 5"]
CHANGES = ["raised the connection pool to {n}", "moved logs to the new collector", "cut p99 latency by {n} ms",
           "upgraded the base image", "fixed a retry storm on timeouts", "added a /healthz detail field",
           "rotated the service certificates", "lowered the cache TTL to {n} s", "removed the legacy v1 endpoint",
           "split the worker pool in two", "added tracing to the batch job", "pinned the client library to 3.{n}"]

names = rng.sample([f"{w}-{r}" for w in WORDS for r in ROLES], 48)
svc = {}
for name in names:
    svc[name] = dict(port=rng.randint(2000, 9999), team=rng.choice(TEAMS), region=rng.choice(REGIONS),
                     db=rng.choice(DBS), dep=None)
for name in names:
    svc[name]["dep"] = rng.choice([n for n in names if n != name])
oncall = {t: rng.sample(PEOPLE, 4) for t in TEAMS}   # weeks 49, 50, 51, 52

os.makedirs("docs/services", exist_ok=True); os.makedirs("docs/teams", exist_ok=True); os.makedirs("docs/incidents", exist_ok=True)
for name, s in svc.items():
    log = []
    for k in range(70):
        m, d = rng.randint(1, 11), rng.randint(1, 28)
        log.append(f"- 2026-{m:02d}-{d:02d}: {rng.choice(CHANGES).format(n=rng.randint(2, 90))} (PR #{rng.randint(1000, 9999)})")
    log.sort()
    facts = (f"## Config\n\n- Port: {s['port']}\n- Owner: team {s['team']}\n- Region: {s['region']}\n"
             f"- Database: {s['db']}\n- Depends on: {s['dep']}\n")
    half = len(log) // 2
    open(f"docs/services/{name}.md", "w").write(f"# {name}\n\nThe {name} service. Changelog first, config below.\n\n"
        "## Changelog (part 1)\n\n" + "\n".join(log[:half]) + "\n\n" + facts + "\n## Changelog (part 2)\n\n" + "\n".join(log[half:]) + "\n")
for t in TEAMS:
    rota = "\n".join(f"- Week {w}: {p}" for w, p in zip((49, 50, 51, 52), oncall[t]))
    owned = ", ".join(sorted(n for n, s in svc.items() if s["team"] == t)) or "none"
    open(f"docs/teams/{t.lower()}.md", "w").write(f"# Team {t}\n\nSlack: #team-{t.lower()}\n\n## On-call rota (December 2026)\n\n{rota}\n\n## Services\n\n{owned}\n")
inc = []
for k in range(30):
    name = rng.choice(names)
    cause = rng.choice(["an expired certificate", "a full disk on the primary", "a bad config push", "a dependency timeout",
                        "a memory leak in the worker", "a DNS change", "a schema migration lock"])
    day = rng.randint(1, 15)
    iid = f"INC-{4100 + k}"
    inc.append((iid, name, cause, day))
    open(f"docs/incidents/{iid}.md", "w").write(f"# {iid}\n\nDate: 2026-12-{day:02d}\nService: {name}\nSeverity: SEV-{rng.randint(1, 3)}\n\n"
        f"## Root cause\n\nThe outage was caused by {cause}.\n\n## Timeline\n\n" +
        "\n".join(f"- {rng.randint(0, 23):02d}:{rng.randint(0, 59):02d} {rng.choice(['alert fired', 'paged on-call', 'rolled back', 'mitigated', 'all clear'])}" for _ in range(12)) + "\n")

q = []
for name in rng.sample(names, 10):
    q.append(dict(q=f"Which port does the {name} service use?", a=str(svc[name]["port"]), kind="lookup"))
for name in rng.sample(names, 10):
    t = svc[name]["team"]
    q.append(dict(q=f"Who is on call in week 51 for the team that owns {name}?", a=oncall[t][2], kind="two-hop"))
for iid, name, cause, day in rng.sample(inc, 10):
    q.append(dict(q=f"What was the root cause of the {name} outage on 2026-12-{day:02d}?", a=cause, kind="incident"))
for name in rng.sample(names, 10):
    d = svc[name]["dep"]
    q.append(dict(q=f"{name} depends on another service. Which region does that service run in?", a=svc[d]["region"], kind="two-hop"))
json.dump(q, open("questions.json", "w"), indent=1)
print(len(os.listdir("docs/services")) + len(os.listdir("docs/teams")) + len(os.listdir("docs/incidents")), "files,", len(q), "questions")
