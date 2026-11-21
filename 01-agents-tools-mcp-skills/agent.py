"""A whole agent: the model decides, our code acts, the result goes back, again until it answers.
  python agent.py tool  "question"   the tool lives in this file
  python agent.py mcp   "question"   the tool comes from mcp_server.py over MCP
  python agent.py skill "question"   + skills: only name and description until the model loads one
Run: uv run --with mcp==2.3.0 python agent.py ...
Env: VLLM_URL (default http://localhost:8000/v1), VLLM_MODEL, VLLM_API_KEY."""
import asyncio, glob, json, os, sys, urllib.request
import tools

URL = os.environ.get("VLLM_URL", "http://localhost:8000/v1")
MODEL = os.environ.get("VLLM_MODEL", "qwen3.8-27b")
HERE = os.path.dirname(os.path.abspath(__file__))


def chat(messages, schemas):
    req = urllib.request.Request(URL + "/chat/completions", json.dumps(
        {"model": MODEL, "messages": messages, "tools": schemas, "max_tokens": 2000}).encode(),
        {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("VLLM_API_KEY", "")})
    r = json.load(urllib.request.urlopen(req, timeout=300))
    print(f"  [model] prompt {r['usage']['prompt_tokens']} tokens", file=sys.stderr)
    return r["choices"][0]["message"]


def skills():
    """name -> (description, body): only the description goes into the prompt up front"""
    out = {}
    for f in glob.glob(os.path.join(HERE, "skills/*/SKILL.md")):
        _, head, body = open(f).read().split("---", 2)
        meta = dict(l.split(": ", 1) for l in head.strip().splitlines())
        out[meta["name"]] = (meta["description"], body.strip())
    return out


async def run(mode, question, call_mcp=None, mcp_schemas=()):
    system = "You are a helpful lab assistant."
    schemas, sk = list(mcp_schemas) or [tools.SCHEMA], {}
    if mode == "skill":
        sk = skills()
        system += "\nSkills (call load_skill to read one before using it):\n" + "\n".join(f"- {n}: {d}" for n, (d, _) in sk.items())
        schemas.append({"type": "function", "function": {"name": "load_skill", "description": "Read a skill's instructions.",
                        "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}})
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    while True:                                                    # the loop is the agent
        m = chat(messages, schemas)
        messages.append({k: m[k] for k in ("role", "content", "tool_calls") if m.get(k)})
        if not m.get("tool_calls"): return m["content"]
        for c in m["tool_calls"]:
            name, args = c["function"]["name"], json.loads(c["function"]["arguments"] or "{}")
            print(f"  [agent] model asked for {name}({args})", file=sys.stderr)
            if name == "load_skill": result = sk[args["name"]][1]
            elif call_mcp: result = await call_mcp(name, args)
            else: result = json.dumps(tools.spark_stats())         # our code runs it, not the model
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})


async def main(mode, question):
    if mode == "tool": return await run(mode, question)
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    server = StdioServerParameters(command=sys.executable, args=[os.path.join(HERE, "mcp_server.py")])
    async with stdio_client(server) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        listed = (await s.list_tools()).tools
        print(f"  [mcp] server offers: {[t.name for t in listed]}", file=sys.stderr)
        schemas = [{"type": "function", "function": {"name": t.name, "description": t.description or "",
                    "parameters": t.input_schema}} for t in listed]
        async def call_mcp(n, a): return "\n".join(x.text for x in (await s.call_tool(n, a)).content if hasattr(x, "text"))
        return await run(mode, question, call_mcp, schemas)


if __name__ == "__main__":
    print(asyncio.run(main(sys.argv[1], sys.argv[2])))
