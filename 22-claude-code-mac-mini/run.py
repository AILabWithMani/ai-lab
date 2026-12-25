"""Claude Code on 10 coding tasks, local model vs Claude.

    python3 run.py one <arm> <task> <trial>     # arm: local | nothink | lean (both need serve-*.sh) | claude
    python3 run.py all <arm> <trials>           # every task, trials times
    python3 run.py score                        # the scoreboard over runs/
"""
import json, os, pathlib, shutil, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
TASKS = {t["id"]: t for t in json.loads((HERE / "tasks.json").read_text())}
CLAUDE = os.path.expanduser("~/.local/bin/claude")
LOCAL_URL = "http://127.0.0.1:8092"
LOCAL_MODEL = "qwen4-35b-a3b"
LIMIT_S = 1200
LEAN = ["--tools", "Bash,Read,Edit,Write,Glob,Grep"]   # lean arm: only the 6 tools a coding task needs, so a shorter system prompt


def env_for(arm):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
    home = HERE / f"cc-home-{'claude' if arm == 'claude' else 'local'}"              # clean Claude Code settings: no user plugins, MCP or CLAUDE.md
    home.mkdir(exist_ok=True)
    env["CLAUDE_CONFIG_DIR"] = str(home)
    env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1"
    if arm in ("local", "nothink", "capture", "lean"):             # the three lines that point Claude Code at llama-server
        env["ANTHROPIC_BASE_URL"] = "http://127.0.0.1:8093" if arm == "capture" else LOCAL_URL  # capture: via tap.py
        env["ANTHROPIC_AUTH_TOKEN"] = "local"
        env["ANTHROPIC_API_KEY"] = ""
        for k in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
                  "ANTHROPIC_DEFAULT_HAIKU_MODEL"):
            env[k] = LOCAL_MODEL
    else:                                       # normal sign-in, linked (not copied) into the clean home
        cred = home / ".credentials.json"
        if not cred.exists():
            cred.symlink_to(os.path.expanduser("~/.claude/.credentials.json"))
    return env


def one(arm, tid, trial):
    out = HERE / "runs" / arm / f"{tid}-{trial}"
    if out.exists(): shutil.rmtree(out)
    repo = out / "repo"
    shutil.copytree(HERE / "shop", repo)
    git = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True)
    git("init", "-q"); git("add", "-A"); git("-c", "user.name=lab", "-c", "user.email=lab@local", "commit", "-qm", "start")
    t0 = time.time()
    try:
        p = subprocess.run([CLAUDE, "-p", TASKS[tid]["prompt"], "--output-format", "stream-json", "--verbose",
                            "--dangerously-skip-permissions"] + (LEAN if arm == "lean" else []), cwd=repo, env=env_for(arm),
                           capture_output=True, text=True, timeout=LIMIT_S)
        stream, timed_out = p.stdout, False
    except subprocess.TimeoutExpired as e:
        stream, timed_out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), True
    wall = time.time() - t0
    (out / "transcript.jsonl").write_text(stream)
    final = {}
    for line in stream.splitlines():
        try: m = json.loads(line)
        except ValueError: continue
        if m.get("type") == "result": final = m
        if m.get("type") == "system" and m.get("subtype") == "init": model = m.get("model")
    shutil.copy(HERE / "hidden" / f"{tid}.py", repo / f"hidden_{tid}.py")
    t = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"hidden_{tid}.py"],
                       cwd=repo, capture_output=True, text=True, timeout=120)
    (out / "test.txt").write_text(t.stdout + t.stderr)
    r = {"arm": arm, "task": tid, "trial": trial, "passed": t.returncode == 0, "wall_s": round(wall, 1),
         "timed_out": timed_out, "model": locals().get("model"), "turns": final.get("num_turns"),
         "cost_usd": final.get("total_cost_usd"), "usage": final.get("usage"),
         "agent_says_done": final.get("subtype") == "success" and not final.get("is_error")}
    (out / "result.json").write_text(json.dumps(r, indent=1))
    print(f"{arm} {tid} #{trial}: {'PASS' if r['passed'] else 'FAIL'}  {wall/60:.1f} min  turns {r['turns']}", flush=True)
    return r


def score():
    rows = [json.loads(p.read_text()) for p in sorted((HERE / "runs").glob("*/*/result.json"))]
    for arm in ("local", "nothink", "lean", "claude"):
        rs = [r for r in rows if r["arm"] == arm]
        if not rs: continue
        n = len({r["trial"] for r in rs})
        print(f"\n{arm} ({rs[0]['model']}), {n} trial(s)")
        print(f"{'task':<14}{'passed':>8}{'min/task':>10}{'turns':>7}{'said done but failed':>22}")
        for tid in TASKS:
            tr = [r for r in rs if r["task"] == tid]
            if not tr: continue
            p = sum(r["passed"] for r in tr)
            liar = sum(r["agent_says_done"] and not r["passed"] for r in tr)
            print(f"{tid:<14}{p:>5}/{len(tr):<2}{sum(r['wall_s'] for r in tr)/len(tr)/60:>10.1f}"
                  f"{sum(r['turns'] or 0 for r in tr)/len(tr):>7.0f}{liar:>22}")
        p = sum(r["passed"] for r in rs)
        cost = sum(r["cost_usd"] or 0 for r in rs)
        print(f"{'ALL':<14}{p:>5}/{len(rs):<2}{sum(r['wall_s'] for r in rs)/len(rs)/60:>10.1f}"
              f"   (Claude Code's own cost estimate: ${cost:.2f})")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "one": one(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    elif cmd == "all":
        for trial in range(1, int(sys.argv[3]) + 1):
            for tid in TASKS: one(sys.argv[2], tid, trial)
    elif cmd == "score": score()
