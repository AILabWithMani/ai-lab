"""Claude Code on 10 harder coding tasks (tasks v2) in a real project (TinyDB), local quants vs Claude.

    .venv/bin/python run.py one <arm> <task> <trial>    # arm: claude | q2 | q3 | q4 | q8 (local arms need ./serve.sh <arm>)
    .venv/bin/python run.py all <arm> <trials>          # every task, trials times
    .venv/bin/python run.py score                       # the scoreboard over runs/

Each run works on a fresh git copy of project/ (plus setup/<task>.patch if there is one) outside this
folder, so the agent can't see hidden/ or reference/. Kept per run in runs/<arm>/<task>-<trial>/:
transcript.jsonl, diff.patch (what the agent changed), test.txt (hidden test output), result.json.
"""
import json, os, pathlib, shutil, subprocess, sys, tempfile, time
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
SET = os.environ.get("TASKSET", "hard")  # hard = tasks v2 in project/; everyday = video 21's 10 tasks in its shop/
SRC = HERE if SET == "hard" else HERE.parent / "21"
PROJECT, HIDDEN = SRC / ("project" if SET == "hard" else "shop"), SRC / "hidden"
RUNS = HERE / ("runs" if SET == "hard" else "runs-everyday")
TASKS = {t["id"]: t for t in json.loads((SRC / "tasks.json").read_text())}
CLAUDE = os.path.expanduser("~/.local/bin/claude")
VENV = HERE / ".venv"                    # pytest + pyyaml for the project; also first on the agent's PATH
LOCAL_URL = "http://127.0.0.1:8092"
LOCAL_MODEL = "qwen4-35b-a3b"
LOCAL_CTX = 65536                        # same as serve.sh -c
QUANTS = ("q2", "q3", "q4", "q8", "q4big", "cnq4", "cnq8", "oss120", "q4p")  # #24: Coder-Next Q4/Q8, gpt-oss-120b
ALIAS = {"cnq4": "qwen3-coder-next", "cnq8": "qwen3-coder-next", "oss120": "gpt-oss-120b"}  # q4big: Q4 with 128K context (the one-change control)        # all served by serve.sh <quant> on :8092, one at a time
ARMS = ("claude",) + QUANTS
LIMIT_S = {"claude": 1800, "cnq4": 1800, "cnq8": 1800, "oss120": 1800, "q4p": 1800}  # #24: 30-min cap, 3 runs at once               # per run; local arms get longer: hard tasks can need over 20 min
LOCAL_LIMIT_S = 3600


def env_for(arm):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
    home = HERE / f"cc-home-{'claude' if arm == 'claude' else 'local'}"   # clean Claude Code settings: no user plugins, MCP or CLAUDE.md
    home.mkdir(exist_ok=True)
    env["CLAUDE_CONFIG_DIR"] = str(home)
    env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1"
    env["PATH"] = f"{VENV / 'bin'}:{env['PATH']}"
    if arm in QUANTS:                    # the lines that point Claude Code at llama-server
        env["ANTHROPIC_BASE_URL"] = LOCAL_URL
        env["ANTHROPIC_AUTH_TOKEN"] = "local"
        env["ANTHROPIC_API_KEY"] = ""
        env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] = str(131072 if arm == "q4big" else LOCAL_CTX)
        for k in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
                  "ANTHROPIC_DEFAULT_HAIKU_MODEL"):
            env[k] = ALIAS.get(arm, LOCAL_MODEL)
    elif arm == "claude":                # normal sign-in, linked (not copied) into the clean home
        cred = home / ".credentials.json"
        if not cred.is_symlink():
            cred.symlink_to(os.path.expanduser("~/.claude/.credentials.json"))
    else:
        sys.exit(f"unknown arm {arm}; use one of {ARMS}")
    return env


def served_path():
    """model_path llama-server on :8092 has loaded, or None."""
    try:
        import urllib.request
        return json.load(urllib.request.urlopen(LOCAL_URL + "/props", timeout=5)).get("model_path")
    except Exception:
        return None


def served_quant():
    """Which quant llama-server on :8092 has loaded (the folder of model_path in /props), or None."""
    try:
        import urllib.request
        props = json.load(urllib.request.urlopen(LOCAL_URL + "/props", timeout=5))
        return pathlib.Path(props.get("model_path", "")).parent.name or None
    except Exception:
        return None


def tool_log(stream):
    """Steps and tool-call errors from a stream-json transcript."""
    calls, names, errors = Counter(), {}, []
    for line in stream.splitlines():
        try: m = json.loads(line)
        except ValueError: continue
        content = (m.get("message") or {}).get("content")
        if not isinstance(content, list): continue
        for c in content:
            if c.get("type") == "tool_use":
                calls[c.get("name")] += 1
                names[c.get("id")] = c.get("name")
            elif c.get("type") == "tool_result" and c.get("is_error"):
                text = c.get("content")
                if isinstance(text, list):
                    text = " ".join(x.get("text", "") for x in text if isinstance(x, dict))
                errors.append({"tool": names.get(c.get("tool_use_id"), "?"), "error": str(text)[:300]})
    return {"steps": sum(calls.values()), "calls": dict(calls), "tool_errors": len(errors),
            "errors_by_tool": dict(Counter(e["tool"] for e in errors)), "errors": errors}


def one(arm, tid, trial):
    env = env_for(arm)
    if arm in QUANTS:
        q = served_path()
        want = {"q2": "Qwen4-35B-A3B-GGUF/UD-Q2_K_XL/", "q3": "Qwen4-35B-A3B-GGUF/UD-Q3_K_XL/", "q4": "Qwen4-35B-A3B-GGUF/UD-Q4_K_XL/",
                "q8": "Qwen4-35B-A3B-GGUF/Q8_0/", "q4big": "Qwen4-35B-A3B-GGUF/UD-Q4_K_XL/",
                "cnq4": "Qwen3-Coder-Next-UD-Q4_K_XL", "cnq8": "Qwen3-Coder-Next-GGUF/Q8_0/", "oss120": "gpt-oss-120b-MXFP4", "q4p": "Qwen4-35B-A3B-GGUF/UD-Q4_K_XL/"}[arm]
        if want not in (q or ""):
            sys.exit(f"llama-server on :8092 serves {q}, not {want}: run ./serve.sh {arm} first")
    out = RUNS / arm / f"{tid}-{trial}"
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    work = pathlib.Path(tempfile.mkdtemp(prefix=f"ailab23-{arm}-{tid}-{trial}-"))
    repo = work / "repo"
    shutil.copytree(PROJECT, repo, ignore=shutil.ignore_patterns("__pycache__"))
    git = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True)
    setup = HERE / "setup" / f"{tid}.patch" if SET == "hard" else HERE / "none"
    if setup.exists():
        subprocess.run(["git", "apply", str(setup)], cwd=repo, check=True)
    git("init", "-q"); git("add", "-A"); git("-c", "user.name=lab", "-c", "user.email=lab@local", "commit", "-qm", "start")
    limit = LIMIT_S.get(arm, LOCAL_LIMIT_S)
    t0 = time.time()
    try:
        p = subprocess.run([CLAUDE, "-p", TASKS[tid]["prompt"], "--output-format", "stream-json", "--verbose",
                            "--dangerously-skip-permissions"], cwd=repo, env=env,
                           capture_output=True, text=True, timeout=limit)
        stream, timed_out = p.stdout, False
    except subprocess.TimeoutExpired as e:
        stream, timed_out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), True
    wall = time.time() - t0
    (out / "transcript.jsonl").write_text(stream)
    final, model = {}, None
    for line in stream.splitlines():
        try: m = json.loads(line)
        except ValueError: continue
        if m.get("type") == "result": final = m
        if m.get("type") == "system" and m.get("subtype") == "init": model = m.get("model")
    git("add", "-A")
    (out / "diff.patch").write_text(git("diff", "--cached", "HEAD").stdout)
    shutil.copy(HIDDEN / f"{tid}.py", repo / f"hidden_{tid}.py")
    try:
        t = subprocess.run([str(VENV / "bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", f"hidden_{tid}.py"],
                           cwd=repo, capture_output=True, text=True, timeout=600)
        test_out, passed = t.stdout + t.stderr, t.returncode == 0
    except subprocess.TimeoutExpired:
        test_out, passed = "hidden test timed out after 600 s", False
    (out / "test.txt").write_text(test_out)
    tools = tool_log(stream)
    (out / "tools.json").write_text(json.dumps(tools, indent=1))
    r = {"arm": arm, "task": tid, "trial": trial, "passed": passed, "wall_s": round(wall, 1),
         "timed_out": timed_out, "limit_s": limit, "model": model, "turns": final.get("num_turns"),
         "steps": tools["steps"], "tool_errors": tools["tool_errors"], "errors_by_tool": tools["errors_by_tool"],
         "cost_usd": final.get("total_cost_usd"), "usage": final.get("usage"),
         "agent_says_done": final.get("subtype") == "success" and not final.get("is_error")}
    (out / "result.json").write_text(json.dumps(r, indent=1))
    shutil.rmtree(work, ignore_errors=True)
    print(f"{arm} {tid} #{trial}: {'PASS' if passed else 'FAIL'}  {wall/60:.1f} min  turns {r['turns']}  "
          f"steps {r['steps']}  tool errors {r['tool_errors']}{'  TIMEOUT' if timed_out else ''}", flush=True)
    return r


def score():
    rows = [json.loads(p.read_text()) for p in sorted(RUNS.glob("*/*/result.json"))]
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        if not rs: continue
        n = len({r["trial"] for r in rs})
        print(f"\n{arm} ({rs[0]['model']}), {n} trial(s)")
        print(f"{'task':<18}{'passed':>8}{'min/task':>10}{'turns':>7}{'steps':>7}{'tool err':>9}{'said done but failed':>22}")
        for tid in TASKS:
            tr = [r for r in rs if r["task"] == tid]
            if not tr: continue
            avg = lambda k: sum(r.get(k) or 0 for r in tr) / len(tr)
            liar = sum(r["agent_says_done"] and not r["passed"] for r in tr)
            print(f"{tid:<18}{sum(r['passed'] for r in tr):>5}/{len(tr):<2}{avg('wall_s')/60:>10.1f}"
                  f"{avg('turns'):>7.0f}{avg('steps'):>7.0f}{avg('tool_errors'):>9.1f}{liar:>22}")
        cost = sum(r["cost_usd"] or 0 for r in rs)
        print(f"{'ALL':<18}{sum(r['passed'] for r in rs):>5}/{len(rs):<2}{sum(r['wall_s'] for r in rs)/len(rs)/60:>10.1f}"
              f"   (Claude Code's own cost estimate: ${cost:.2f})")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "one": one(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    elif cmd == "all":
        for trial in range(1, int(sys.argv[3]) + 1):
            for tid in [t for t in TASKS if not os.environ.get("ONLY") or t in os.environ["ONLY"].split(",")]:
                if (RUNS / sys.argv[2] / f"{tid}-{trial}" / "result.json").exists(): continue  # resumable
                one(sys.argv[2], tid, trial)
    elif cmd == "score": score()
