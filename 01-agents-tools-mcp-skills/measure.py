"""Claim #21: prompt tokens the model receives for N tool definitions vs N skills' metadata.
Each tool is a realistic MCP-style definition; each skill is one name + description line. Counted by the server
(usage.prompt_tokens, max_tokens=1), so the numbers are the model's own tokenizer, chat template included."""
import json, os
import agent

Q = [{"role": "user", "content": "hi"}]
TOOL = {"type": "function", "function": {"name": "query_{i}", "description":
        "Run a read-only SQL query against database {i} and return up to 100 rows as JSON. Use for analytics questions.",
        "parameters": {"type": "object", "properties": {
            "sql": {"type": "string", "description": "A single SELECT statement."},
            "limit": {"type": "integer", "description": "Maximum rows, default 100."}}, "required": ["sql"]}}}
SKILL = "- report-{i}: Write the weekly report for team {i} in the house format. Use when asked for team {i}'s weekly report."


def tokens(system, schemas):
    import urllib.request
    body = {"model": agent.MODEL, "messages": [{"role": "system", "content": system}] + Q, "max_tokens": 1}
    if schemas: body["tools"] = schemas
    req = urllib.request.Request(agent.URL + "/chat/completions", json.dumps(body).encode(),
          {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("VLLM_API_KEY", "")})
    return json.load(urllib.request.urlopen(req, timeout=120))["usage"]["prompt_tokens"]


base = tokens("You are a helpful lab assistant.", [])
print(f"model {agent.MODEL}; empty prompt {base} tokens")
print("N\ttools\tskills (metadata)")
for n in (1, 10, 50):
    t = tokens("You are a helpful lab assistant.", [json.loads(json.dumps(TOOL).replace("{i}", str(i))) for i in range(n)]) - base
    s = tokens("You are a helpful lab assistant.\nSkills:\n" + "\n".join(SKILL.format(i=i) for i in range(n)), []) - base
    print(f"{n}\t{t}\t{s}")
full = tokens("You are a helpful lab assistant.\n" + open(os.path.join(agent.HERE, "skills/spark-report/SKILL.md")).read(), []) - base
print(f"one skill fully loaded (spark-report): {full} tokens, paid only when used")
