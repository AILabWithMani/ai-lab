"""score.py: can this local model call tools? Berkeley Function Calling Leaderboard (BFCL v3) sets, scored like BFCL's
AST check: one call, right function, every argument a value BFCL accepts, nothing invented.

    python3 score.py <base_url> <model> <set> [limit]     set = simple | multiple | irrelevance
    python3 score.py http://localhost:8109/v1 lab simple

Prints each miss with its reason and the score with its standard error. Thinking is off (enable_thinking=False):
the same prompt and greedy decoding for every model."""
import json, math, sys, concurrent.futures as cf
from urllib.request import Request, urlopen

TYPES = {"dict": "object", "float": "number", "tuple": "array", "any": "string"}


def fix(schema):
    """BFCL's schemas use Python type names; the OpenAI tools API wants JSON Schema ones."""
    if isinstance(schema, dict):
        out = {k: fix(v) for k, v in schema.items()}
        if isinstance(out.get("type"), str) and out["type"] in TYPES: out["type"] = TYPES[out["type"]]
        return out
    return [fix(v) for v in schema] if isinstance(schema, list) else schema


def tool(f):  # dots are not allowed in OpenAI function names; BFCL itself maps them to underscores
    return {"type": "function", "function": {"name": f["name"].replace(".", "_"), "description": f["description"],
                                             "parameters": fix(f["parameters"])}}


def ask(base, model, item):
    body = {"model": model, "messages": item["question"][0], "tools": [tool(f) for f in item["function"]],
            "temperature": 0, "max_tokens": 512, "chat_template_kwargs": {"enable_thinking": False}}
    req = Request(base + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    msg = json.load(urlopen(req, timeout=300))["choices"][0]["message"]
    return [(c["function"]["name"], c["function"]["arguments"]) for c in msg.get("tool_calls") or []]


def same(v, ok):
    if isinstance(v, str) and isinstance(ok, str): return v.strip().lower() == ok.strip().lower()
    if isinstance(v, (int, float)) and isinstance(ok, (int, float)) and not isinstance(v, bool): return float(v) == float(ok)
    if isinstance(v, list) and isinstance(ok, list): return len(v) == len(ok) and all(same(a, b) for a, b in zip(v, ok))
    if isinstance(v, dict) and isinstance(ok, dict):
        return v.keys() == ok.keys() and all(any(same(v[k], o) for o in ok[k]) for k in ok)
    return v == ok


def check(calls, truth, funcs):
    """None if right, else the reason. truth: BFCL ground truth ({} for irrelevance: right = no call at all)."""
    if truth is None: return None if not calls else f"called {calls[0][0]} but no tool fits"
    if not calls: return "no tool call (answered in text)"
    if len(calls) > 1: return f"{len(calls)} calls, wanted 1"
    (want, allowed), = truth[0].items()
    name, raw = calls[0]
    if name != want.replace(".", "_"): return f"wrong function {name} (wanted {want})"
    try: args = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError: return "arguments are not valid JSON"
    props = next(f for f in funcs if f["name"] == want)["parameters"]["properties"]
    for k in args:
        if k not in props: return f"invented argument {k}"
    for k, ok in allowed.items():
        if k not in args:
            if "" not in ok: return f"missing argument {k}"
        elif not any(same(args[k], o) for o in ok if o != ""): return f"{k}={json.dumps(args[k])} (accepted {ok})"
    return None


def main(base, model, which, limit=None):
    items = [json.loads(l) for l in open(f"data/BFCL_v3_{which}.json")]
    truth = {} if which == "irrelevance" else {
        json.loads(l)["id"]: json.loads(l)["ground_truth"] for l in open(f"data/possible_answer/BFCL_v3_{which}.json")}
    items = items[:int(limit)] if limit else items
    with cf.ThreadPoolExecutor(8) as ex:
        got = list(ex.map(lambda it: ask(base, model, it), items))
    right = 0
    for it, calls in zip(items, got):
        why = check(calls, truth.get(it["id"]), it["function"])
        if why: print(f"  miss {it['id']}: {why}")
        right += why is None
    p, n = right / len(items), len(items)
    print(f"{model} {which}: {right}/{n} = {100 * p:.1f}% (± {100 * math.sqrt(p * (1 - p) / n):.1f} points)")


if __name__ == "__main__":
    main(*sys.argv[1:])
