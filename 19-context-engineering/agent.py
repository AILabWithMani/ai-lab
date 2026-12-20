"""A small agent that answers questions about a company's docs (docs/, made by docs.py), run under different
context-engineering setups. Same model, same tools' behaviour, same 40 questions; only what goes into the context changes.

Setups, scenario A (tool bloat: each question starts a fresh context):
  baseline          4 MCP servers connected (99 tool definitions) + the agent's own 3 tools
  select            only the agent's own 3 tools (the MCP servers this task never uses are left out)
  isolate           like baseline, but a sub-agent with a fresh context reads the files and returns a short answer
Scenario B (a long working session: all questions in one chat, the agent's own tools only):
  session           the full history is kept
  session-compress  compaction: earlier questions' turns are replaced by a summary, one line each (question -> answer)
  session-write     the agent keeps a notes file; only the notes and the current question's last step are sent

usage: agent.py SETUP [n_questions]       prints one line per question, then the totals; appends to runs.csv"""
import csv, glob, json, os, re, sys, time, urllib.error, urllib.request

URL = "http://127.0.0.1:8091"
MAX_STEPS = 12
SYSTEM = ("You are a helpful engineering assistant for the Acme platform team. You answer questions about Acme's "
          "services, teams and incidents using the company docs. The docs are Markdown files under docs/: "
          "docs/services/<service>.md (config and changelog), docs/teams/<team>.md (on-call rota and owned services) "
          "and docs/incidents/INC-<n>.md. Use the tools to find facts; never guess. Search before you read a file. "
          "When you know the answer, reply with one short line: the answer only.")
RULES = ("# AGENTS.md\n\n- Be concise. No preamble.\n- Cite nothing; answer only.\n- Dates are ISO (YYYY-MM-DD).\n"
         "- Week numbers are ISO weeks of 2026.\n- If two docs disagree, the newer one wins.\n"
         "- Never run shell commands; use the tools.\n- Service names are lowercase with a dash, e.g. vega-billing.\n")


def fn(name, desc, props, req):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": req}}}


OWN_TOOLS = [
    fn("search", "Search the docs. Returns the 8 files that best match your words, best first. Read a file to see its facts.",
       {"query": {"type": "string"}}, ["query"]),
    fn("read_file", "Read one doc file in full.", {"path": {"type": "string", "description": "e.g. docs/teams/atlas.md"}}, ["path"]),
    fn("list_files", "List the doc files in a folder.", {"folder": {"type": "string", "description": "e.g. docs/teams"}}, ["folder"]),
]
NOTE_TOOL = fn("write_note", "Save a fact you found to your notes. Only your notes and your last step stay in memory, "
               "so write down every fact you will need.", {"fact": {"type": "string"}}, ["fact"])
ASK_TOOL = fn("ask_researcher", "Ask a researcher to look something up in the docs. It reads the files for you and "
              "replies in at most three lines. Ask one specific question at a time.", {"question": {"type": "string"}}, ["question"])


def mcp_tools():
    out = []
    for name in ("filesystem", "memory", "playwright", "github"):
        for t in json.load(open(f"tools/{name}.json"))["tools"]:
            out.append({"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
                        "parameters": t.get("inputSchema", {"type": "object"})}})
    return out


def run_tool(name, args):
    """the agent's own tools, on the docs folder (MCP tools are in the context but this task never needs them)"""
    if name == "search":   # files that contain the most of the query's words, best first; read them for the facts
        words = set(w for w in re.findall(r"[\w-]+", str(args.get("query", "")).lower()) if len(w) > 2)
        ranked = []
        for p in sorted(glob.glob("docs/**/*.md", recursive=True)):
            text = (p + "\n" + open(p).read()).lower()
            k = sum(w in text for w in words)
            if k: ranked.append((-k, p, open(p).readline().strip()))
        ranked.sort()
        return "\n".join(f"{p} ({-k} of {len(words)} words): {title}" for k, p, title in ranked[:8]) or "no matches"
    if name == "read_file":
        p = os.path.normpath(str(args.get("path", "")))
        return open(p).read() if p.startswith("docs/") and os.path.isfile(p) else f"no such file: {p}"
    if name == "list_files":
        f = os.path.normpath(str(args.get("folder", "docs")))
        return "\n".join(sorted(os.listdir(f))) if f.startswith("docs") and os.path.isdir(f) else f"no such folder: {f}"
    return f"tool {name} is not available for this task"


def chat(messages, tools):
    body = {"messages": messages, "tools": tools, "temperature": 0, "max_tokens": 512,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=900))
    except urllib.error.HTTPError as e:
        if "exceed" in e.read().decode().lower(): raise OverflowError
        raise
    return r["choices"][0]["message"], r["usage"]["prompt_tokens"]


class Stats:
    def __init__(self): self.read, self.peak, self.calls = 0, 0, 0

    def add(self, n): self.read += n; self.peak = max(self.peak, n); self.calls += 1


def loop(question, tools, st, clear=False, notes=False, isolate=False, system=SYSTEM, session=None, kept=None, done=None):
    """one question. session: a message list shared by all questions (a long working chat); kept: the notes list"""
    msgs = session if session is not None else []
    if not msgs: msgs.append({"role": "system", "content": system + "\n\n" + RULES})
    msgs.append({"role": "user", "content": question})
    qi = len(msgs) - 1
    kept = [] if kept is None else kept   # write: the notes
    for step in range(MAX_STEPS):
        view = msgs
        if clear and done:   # compaction: earlier questions' turns -> one summary line each (question -> answer)
            summary = "Summary of earlier work in this session:\n" + "\n".join(f"- {q} -> {a}" for q, a in done)
            view = msgs[:1] + [{"role": "user", "content": summary}] + msgs[qi:]
            qi_v = 2
        else:
            qi_v = qi
        if notes:   # only system, notes, the current question and its last step are sent
            head = view[:1] + ([{"role": "user", "content": "Your notes so far:\n" + "\n".join(f"- {k}" for k in kept)}] if kept else [])
            send = head + [view[qi_v]] + view[qi_v + 1:][-2:]
        else:
            send = view
        m, n = chat(send, tools)
        st.add(n)
        calls = m.get("tool_calls") or []
        if not calls:
            answer = (m.get("content") or "").strip()
            if done is not None: done.append((question, answer[:120]))
            msgs.append({"role": "assistant", "content": answer})
            return answer
        msgs.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": calls})
        for c in calls:
            name = c["function"]["name"]
            try: args = json.loads(c["function"].get("arguments") or "{}")
            except ValueError: args = {}
            if name == "write_note" and notes:
                kept.append(str(args.get("fact", ""))); out = "saved"
            elif name == "ask_researcher" and isolate:
                out = loop(str(args.get("question", "")), OWN_TOOLS, st,
                           system=SYSTEM.replace("reply with one short line: the answer only.",
                                                 "reply in at most three lines with the facts you found."))
            else:
                out = run_tool(name, args)
            msgs.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": out})
    return "(gave up after %d steps)" % MAX_STEPS


SETUPS = {
    "baseline": lambda: dict(tools=OWN_TOOLS + mcp_tools()),
    "select": lambda: dict(tools=OWN_TOOLS),
    "isolate": lambda: dict(tools=[ASK_TOOL] + mcp_tools(), isolate=True),
    # a long working session: all questions in one chat, so the history is what grows (own tools only)
    "session": lambda: dict(tools=OWN_TOOLS, session=[]),
    "session-compress": lambda: dict(tools=OWN_TOOLS, clear=True, session=[], done=[]),
    "session-write": lambda: dict(tools=OWN_TOOLS + [NOTE_TOOL], notes=True, session=[], kept=[]),
}


def example_reads():   # for count.py: the files an agent reads for question 6 (two-hop: service -> team -> on-call)
    q = json.load(open("questions.json"))[10]["q"]
    name = re.search(r"owns ([\w-]+)\?", q)[1]
    team = re.search(r"Owner: team (\w+)", open(f"docs/services/{name}.md").read())[1].lower()
    return [f"docs/services/{name}.md", f"docs/teams/{team}.md"]


def fake_step(name, args):
    cid = "call_" + re.sub(r"\W", "", args.get("path", ""))[-8:]
    return [{"role": "assistant", "content": "", "tool_calls": [{"id": cid, "type": "function",
             "function": {"name": name, "arguments": json.dumps(args)}}]},
            {"role": "tool", "tool_call_id": cid, "content": run_tool(name, args)}]


def main():
    setup = sys.argv[1]
    qs = json.load(open("questions.json"))[: int(sys.argv[2]) if len(sys.argv) > 2 else None]
    cfg = SETUPS[setup]()
    ok = 0; T0 = time.time(); tot = Stats()
    for i, q in enumerate(qs):
        st = Stats(); t0 = time.time()
        try:
            got = loop(q["q"], **cfg, st=st)
        except OverflowError:
            got = "(context window full)"
        hit = q["a"].lower() in got.lower()
        ok += hit
        tot.read += st.read; tot.calls += st.calls; tot.peak = max(tot.peak, st.peak)
        print(f"q{i + 1:02d} {'✓' if hit else '✗'}  model calls {st.calls:2d}  context {st.peak:6,d}  "
              f"tokens read {st.read:7,d}  {time.time() - t0:4.0f} s  | {got.replace(chr(10), ' ')[:34]}", flush=True)
        new = not os.path.exists("runs.csv")
        with open("runs.csv", "a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(["setup", "q", "kind", "ok", "calls", "peak", "read", "seconds", "answer", "got"])
            w.writerow([setup, i + 1, q["kind"], int(hit), st.calls, st.peak, st.read, round(time.time() - t0, 1), q["a"], got[:200]])
    print(f"\n{setup}: correct {ok}/{len(qs)}  model calls {tot.calls}  peak context {tot.peak:,}  "
          f"tokens read {tot.read:,}  time {time.time() - T0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
