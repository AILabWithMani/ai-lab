"""agent.py: can a local model chain tool calls? 100 order-support tasks that need 2, 3, 4 or 6 calls in a row, each
call's output feeding the next (find the customer -> list their orders -> add up -> convert the currency).

The tools really run, on test data made here from a fixed seed (40 customers, their orders, fixed exchange rates:
TEST DATA, not real prices). The model sees the tools through the OpenAI tools API, gets each result back, and keeps
going until it answers in text (at most 10 turns). Right = the expected number appears in its final answer
(1% tolerance; counts exact). Thinking off (THINK=1 turns it on), temperature 0, same for every model.

    python3 agent.py <base_url> <model> [limit]        python3 agent.py http://localhost:8109/v1 lab
    python3 agent.py check                             # self-check: the reference path through the tools gives every answer
"""
import json, math, os, random, re, sys, concurrent.futures as cf
from urllib.request import Request, urlopen

R = random.Random(9)
NAMES = "alice bob carol dave erin frank grace heidi ivan judy ken lena mike nina oscar paula quinn rosa sam tara " \
        "uma victor wendy xavier yara zane amir bea chen dina eli fay gus hana ian jia kofi lia mo noor".split()
CUSTOMERS = {f"{n}@example.com": f"C{100 + i}" for i, n in enumerate(NAMES)}
ORDERS = {cid: sorted(({"order_id": f"O{cid[1:]}{k}", "date": f"2026-{R.randint(1, 11):02d}-{R.randint(1, 28):02d}",
                        "total_usd": round(R.uniform(12, 480), 2), "status": R.choice(["shipped", "shipped", "pending"])}
                       for k in range(R.randint(2, 6))), key=lambda o: o["date"]) for cid in CUSTOMERS.values()}
RATES = {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "JPY": 151.0, "INR": 84.0}   # TEST DATA, fixed

TOOLS = [{"type": "function", "function": {"name": n, "description": d, "parameters": {
    "type": "object", "properties": {k: {"type": t, "description": kd} for k, t, kd in ps}, "required": [k for k, _, _ in ps]}}}
    for n, d, ps in [
        ("find_customer", "Look up a customer's ID from their email address.", [("email", "string", "customer email")]),
        ("list_orders", "List a customer's orders: order_id, date (YYYY-MM-DD), total_usd, status.", [("customer_id", "string", "e.g. C105")]),
        ("calculator", "Evaluate an arithmetic expression, e.g. '12.5 + 30.25'.", [("expression", "string", "numbers and + - * / ( )")]),
        ("convert_currency", "Convert an amount from one currency to another (USD, EUR, GBP, JPY, INR).",
         [("amount", "number", "amount"), ("from_currency", "string", "e.g. USD"), ("to_currency", "string", "e.g. EUR")])]]


SYSTEM = ("You are an order-support assistant. Use the tools to look up every fact you need; never guess an ID or "
          "a number. When you have the answer, reply with it in one sentence.")


def run_tool(name, args):
    """the real tools; a bad call gets an error back, as a real API would, so the model can recover"""
    try:
        if name == "find_customer":
            cid = CUSTOMERS.get(str(args["email"]).strip().lower())
            return {"customer_id": cid} if cid else {"error": "no customer with that email"}
        if name == "list_orders":
            o = ORDERS.get(str(args["customer_id"]).strip())
            return {"orders": o} if o else {"error": "unknown customer_id"}
        if name == "calculator":
            e = str(args["expression"])
            if not re.fullmatch(r"[\d\s.+\-*/()]+", e) or "**" in e: return {"error": "only numbers and + - * / ( )"}
            return {"result": round(eval(e), 4)}   # safe: digits and operators only (checked above)
        if name == "convert_currency":
            f, t = str(args["from_currency"]).upper(), str(args["to_currency"]).upper()
            if f not in RATES or t not in RATES: return {"error": "unsupported currency"}
            return {"amount": round(float(args["amount"]) / RATES[f] * RATES[t], 2), "currency": t}
        return {"error": f"no tool named {name}"}
    except (KeyError, ValueError, TypeError, SyntaxError, ZeroDivisionError) as e:
        return {"error": f"bad arguments: {e}"}


def latest(cid): return ORDERS[cid][-1]


def tasks():
    """(steps, question, answer, exact); steps = fewest tool calls that answer it"""
    R2, out, emails = random.Random(5), [], list(CUSTOMERS)
    for i in range(25):
        a, b = R2.sample(emails, 2); ca, cb = CUSTOMERS[a], CUSTOMERS[b]
        cur = R2.choice(["EUR", "GBP", "JPY", "INR"])
        shipped = round(sum(o["total_usd"] for o in ORDERS[ca] if o["status"] == "shipped"), 2)
        out += [(2, f"How many orders has {a} placed?", len(ORDERS[ca]), True),
                (3, f"What was the total of {a}'s most recent order, in {cur}?",
                 round(latest(ca)["total_usd"] * RATES[cur], 2), False),
                (4, f"What is the combined total of all of {a}'s shipped orders, in {cur}?",
                 round(shipped * RATES[cur], 2), False),
                (6, f"Add up the most recent order of {a} and the most recent order of {b}. What is that sum in {cur}?",
                 round((latest(ca)["total_usd"] + latest(cb)["total_usd"]) * RATES[cur], 2), False)]
    return out


def right(text, answer, exact):
    nums = [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.?\d*", text or "")]
    return any(n == answer if exact else math.isclose(n, answer, rel_tol=0.01) for n in nums)


THINK = os.environ.get("THINK") == "1"   # THINK=1: the model thinks before each step (needs --reasoning-parser)


def chat(base, model, msgs):
    body = {"model": model, "messages": msgs, "tools": TOOLS, "temperature": 0, "max_tokens": 4096 if THINK else 512,
            "chat_template_kwargs": {"enable_thinking": THINK}}
    req = Request(base + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urlopen(req, timeout=300))["choices"][0]["message"]


def solve(base, model, q):
    """the agent loop: returns (final text, tool calls made, why it stopped)"""
    msgs, calls = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}], 0
    for _ in range(10):
        m = chat(base, model, msgs)
        if not m.get("tool_calls"): return m.get("content") or "", calls, "answered"
        msgs.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": m["tool_calls"]})
        for c in m["tool_calls"]:
            calls += 1
            try: args = json.loads(c["function"]["arguments"] or "{}")
            except ValueError: args = None
            res = run_tool(c["function"]["name"], args) if isinstance(args, dict) else {"error": "arguments are not valid JSON"}
            msgs.append({"role": "tool", "tool_call_id": c["id"], "content": json.dumps(res)})
    return "", calls, "gave up after 10 turns"


def main(base, model, limit=None):
    ts = tasks()[:int(limit)] if limit else tasks()
    with cf.ThreadPoolExecutor(8) as ex:
        got = list(ex.map(lambda t: solve(base, model, t[1]), ts))
    by = {}
    for (steps, q, ans, exact), (text, calls, why) in zip(ts, got):
        ok = right(text, ans, exact)
        by.setdefault(steps, []).append(ok)
        if not ok: print(f"  miss ({steps} steps, {calls} calls, {why}): {q} -> wanted {ans}, said: {text.strip()[:90]!r}")
    for steps, oks in sorted(by.items()):
        p = sum(oks) / len(oks)
        print(f"{steps} steps: {sum(oks)}/{len(oks)} = {100 * p:.0f}% (± {100 * math.sqrt(p * (1 - p) / len(oks)):.0f})")
    allok = [o for v in by.values() for o in v]; p = sum(allok) / len(allok)
    print(f"{model} agent: {sum(allok)}/{len(allok)} = {100 * p:.1f}% (± {100 * math.sqrt(p * (1 - p) / len(allok)):.1f} points)")


def check():
    """reference path through the real tools reproduces every expected answer"""
    for steps, q, ans, exact in tasks():
        em = re.findall(r"\S+@example\.com", q); cur = (re.findall(r"in (EUR|GBP|JPY|INR)\?", q) or ["USD"])[0]
        os_ = [run_tool("list_orders", run_tool("find_customer", {"email": e}))["orders"] for e in em]
        if steps == 2: got = len(os_[0])
        else:
            usd = sum(o["total_usd"] for o in os_[0] if o["status"] == "shipped") if steps == 4 else sum(o[-1]["total_usd"] for o in os_)
            usd = run_tool("calculator", {"expression": f"{usd:.2f}"})["result"]
            got = run_tool("convert_currency", {"amount": usd, "from_currency": "USD", "to_currency": cur})["amount"]
        assert right(f"It is {got:,}.", ans, exact), (q, ans, got)
    assert not right("about 3", 4, True) and right("¥12,345.6", 12400, False) and run_tool("calculator", {"expression": "__import__('os')"})["error"] \
        and run_tool("calculator", {"expression": "9**9**9"})["error"]
    print(f"agent ok: {len(tasks())} tasks")


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else main(*sys.argv[1:])
