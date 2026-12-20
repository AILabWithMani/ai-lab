"""What fills an agent's context window: each part in tokens, counted the way the model really sees it.

Every part is rendered through the model's own chat template (/apply-template) and counted with its own tokenizer
(/tokenize); a part's size is how many tokens the prompt grows when it is added. Window size: the server's n_ctx.

usage: count.py            the whole agent, part by part
       count.py tools      each MCP server's tool definitions"""
import json, sys, urllib.request

URL = "http://127.0.0.1:8091"


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))


def size(messages, tools=None):
    body = {"messages": messages}
    if tools: body["tools"] = tools
    prompt = post("/apply-template", body)["prompt"]
    return len(post("/tokenize", {"content": prompt})["tokens"])


def mcp(name):
    """an MCP tool list as the OpenAI-style function list an agent sends the model"""
    return [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
             "parameters": t.get("inputSchema", {"type": "object"})}} for t in json.load(open(f"tools/{name}.json"))["tools"]]


def window():
    return json.load(urllib.request.urlopen(URL + "/props"))["default_generation_settings"]["n_ctx"]


def bar(n, total, w=50):
    return "█" * max(1, round(w * n / total))


if __name__ == "__main__":
    if sys.argv[1:] == ["tools"]:
        base = size([{"role": "user", "content": "hi"}])
        for name in ("filesystem", "memory", "playwright", "github"):
            ts = mcp(name)
            print(f"{name:11s} {len(ts):3d} tools  {size([{'role': 'user', 'content': 'hi'}], ts) - base:7,d} tokens")
        sys.exit()
    import agent   # the demo agent: its system prompt, tools, docs
    n_ctx = window()
    parts, msgs, tools, prev = [], [], [], 0

    def add(label, m=None, t=None):
        global prev
        if m: msgs.extend(m)
        if t: tools.extend(t)
        now = size(msgs or [{"role": "user", "content": ""}], tools)
        parts.append((label, now - prev)); prev = now

    add("system prompt", [{"role": "system", "content": agent.SYSTEM}])
    add("rules file (AGENTS.md)", [{"role": "system", "content": agent.RULES}])
    add("the agent's own 3 tools", t=agent.OWN_TOOLS)
    for name in ("filesystem", "memory", "playwright", "github"):
        add(f"MCP server: {name}", t=mcp(name))
    add("your question", [{"role": "user", "content": json.load(open("questions.json"))[10]["q"]}])
    for path in agent.example_reads():
        add(f"tool result: read {path}", agent.fake_step("read_file", {"path": path}))
    total = sum(n for _, n in parts)
    for label, n in parts:
        print(f"{label:38s} {n:7,d}  {bar(n, n_ctx)}")
    print(f"{'total':38s} {total:7,d}  of {n_ctx:,} ({100 * total / n_ctx:.0f}% of the window)")
