"""Ask public MCP servers for their tools (tools/list) and save them to tools/<name>.json: the exact tool definitions an
AI agent puts into its context when that server is connected.

Each server runs once, at a pinned version, in a throwaway container (--rm, no mounts, no secrets; the GitHub token is
a dummy string). Only initialize and tools/list are sent: no tool ever runs."""
import json, os, subprocess, sys

BOX = ["docker", "run", "-i", "--rm", "--cap-drop=ALL", "--security-opt", "no-new-privileges"]
NODE = BOX + ["node:22-slim", "npx", "-y"]
SERVERS = {
    "filesystem": NODE + ["@modelcontextprotocol/server-filesystem@2.5.0", "/tmp"],
    "memory": NODE + ["@modelcontextprotocol/server-memory@2.2.4"],
    "playwright": NODE + ["@playwright/mcp@0.0.88"],
    "github": BOX + ["-e", "GITHUB_PERSONAL_ACCESS_TOKEN=dummy-not-a-token", "ghcr.io/github/github-mcp-server:v2.4.1", "stdio"],
}


def ask(p, msg):
    p.stdin.write(json.dumps(msg) + "\n"); p.stdin.flush()
    while True:
        line = p.stdout.readline()
        if not line: raise RuntimeError("server closed")
        try: r = json.loads(line)
        except ValueError: continue
        if r.get("id") == msg["id"]: return r


os.makedirs("tools", exist_ok=True)
for name in sys.argv[1:] or SERVERS:
    p = subprocess.Popen(SERVERS[name], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        init = ask(p, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
                       "capabilities": {}, "clientInfo": {"name": "ctx-count", "version": "1"}}})
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"); p.stdin.flush()
        tools = ask(p, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
        info = init["result"].get("serverInfo", {})
        json.dump({"server": info, "tools": tools}, open(f"tools/{name}.json", "w"), indent=1)
        print(f"{name:12s} {info.get('name', '?')} {info.get('version', '?')}: {len(tools)} tools", flush=True)
    except Exception as e:
        print(f"{name:12s} failed: {e}", flush=True)
    finally:
        p.kill()
