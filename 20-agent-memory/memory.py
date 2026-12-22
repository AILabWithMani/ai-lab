# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic", "fastembed", "numpy"]
# ///
"""One agent, one 42-turn conversation, five ways to remember it.

    uv run memory.py none|summary|vector|notes|full [trial]  # one run, writes runs/<type>-<trial>.json
    uv run memory.py score                                   # scoreboard, averaged over trials

The conversation (chat.json) plants 10 facts in the first 30 turns, buries them under ordinary questions,
then asks for them back. One fact changes (the launch date): does the memory give back the old one?
"""
import json, os, re, sys, time
from pathlib import Path

import anthropic

MODEL = "claude-haiku-5-5"
PRICE_IN, PRICE_OUT = 0.10, 0.50  # $ per million tokens, Claude Haiku 5.5
WINDOW = 6  # every memory type keeps the last 6 messages (3 exchanges) word for word
SYSTEM = "You are a helpful coding assistant. Answer in at most three short sentences."
HERE = Path(__file__).parent
client = None  # made in __main__, after the proxy variable is cleared
used = {"in": 0, "out": 0}


def call(system, messages, tools=None):
    kw = {"tools": tools} if tools else {}
    r = client.messages.create(model=MODEL, max_tokens=2000, system=system, messages=messages,
                               output_config={"effort": "low"}, **kw)
    used["in"] += r.usage.input_tokens
    used["out"] += r.usage.output_tokens
    return r


def text(r):
    return " ".join(b.text for b in r.content if b.type == "text").strip()


class Full:  # reference: send the whole conversation every turn
    def context(self, history, q):
        return SYSTEM, history

    def forget(self, dropped): pass


class NoMemory(Full):  # sliding window: anything older than WINDOW messages is gone
    def context(self, history, q):
        return SYSTEM, history[-WINDOW:]


class Summary(NoMemory):  # messages leaving the window are folded into a running summary
    def __init__(self):
        self.summary = ""

    def context(self, history, q):
        s = f"{SYSTEM}\n\nSummary of the earlier conversation:\n{self.summary or '(nothing yet)'}"
        return s, history[-WINDOW:]

    def forget(self, dropped):
        lines = "\n".join(f"{m['role']}: {m['content']}" for m in dropped)
        r = call("You keep a running summary of a conversation between a user and a coding assistant. "
                 "Return only the updated summary, at most 120 words.",
                 [{"role": "user", "content": f"Summary so far:\n{self.summary or '(empty)'}\n\n"
                                              f"New messages:\n{lines}"}])
        self.summary = text(r)


class Vector(NoMemory):  # messages leaving the window are embedded; the 3 closest come back
    K = 3

    def __init__(self):
        from fastembed import TextEmbedding
        self.model = TextEmbedding("BAAI/bge-small-en-v1.5")
        self.chunks, self.vecs = [], []

    def context(self, history, q):
        import numpy as np
        found = []
        if self.chunks:
            qv = next(self.model.query_embed([q]))
            scores = np.array(self.vecs) @ qv
            found = [self.chunks[i] for i in sorted(np.argsort(-scores)[:self.K])]
        s = f"{SYSTEM}\n\nEarlier messages that may be relevant:\n" + ("\n---\n".join(found) or "(none)")
        return s, history[-WINDOW:]

    def forget(self, dropped):
        chunk = "\n".join(f"{m['role']}: {m['content']}" for m in dropped)
        self.chunks.append(chunk)
        self.vecs.append(next(self.model.embed([chunk])))


class Notes(NoMemory):  # the agent saves facts itself with a tool; notes are shown every turn
    TOOLS = [{"name": "remember", "strict": True,
              "description": "Save a lasting fact about the user or their project, to recall in later conversations. "
                             "Use a short key; saving the same key again replaces the old value.",
              "input_schema": {"type": "object", "additionalProperties": False, "required": ["key", "value"],
                               "properties": {"key": {"type": "string"}, "value": {"type": "string"}}}}]
    def __init__(self):
        self.notes = {}

    def context(self, history, q):
        n = "\n".join(f"- {k}: {v}" for k, v in self.notes.items()) or "(none yet)"
        return (f"{SYSTEM} When the user tells you a lasting fact about themselves or their project, save it "
                f"with the remember tool.\n\nYour saved notes:\n{n}"), history[-WINDOW:]


TYPES = {"full": Full, "none": NoMemory, "summary": Summary, "vector": Vector, "notes": Notes}


def turn(mem, history, q):
    system, msgs = mem.context(history, q)
    msgs = msgs + [{"role": "user", "content": q}]
    tools = getattr(mem, "TOOLS", None)
    while True:
        r = call(system, msgs, tools)
        uses = [b for b in r.content if b.type == "tool_use"]
        if r.stop_reason != "tool_use" or not uses:
            return text(r)
        msgs = msgs + [{"role": "assistant", "content": r.content}]
        results = []
        for b in uses:
            key, value = str(b.input.get("key", "")).strip(), str(b.input.get("value", "")).strip()
            if key and value:
                mem.notes[key] = value
                print(f"      \033[36m[remember] {key} = {value}\033[0m")
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": "saved"})
        msgs = msgs + [{"role": "user", "content": results}]


def run(kind, trial="1"):
    mem, history, answers = TYPES[kind](), [], []
    chat = json.loads((HERE / "chat.json").read_text())
    t0 = time.time()
    for i, t in enumerate(chat, 1):
        q = t.get("say") or t["ask"]
        a = turn(mem, history, q)
        history += [{"role": "user", "content": q}, {"role": "assistant", "content": a}]
        if len(history) > WINDOW:  # the oldest exchange leaves the window
            mem.forget(history[-WINDOW - 2:-WINDOW])
        if "ask" in t:
            low = a.lower()
            ok = any(re.search(rf"\b{e}", low) for e in t["expect"])  # word start: 'tom' not in 'custom'
            stale = any(re.search(rf"\b{o}", low) for o in t.get("old", [])) and not ok
            mark = "\033[32m✓\033[0m" if ok else ("\033[33m✗ OLD\033[0m" if stale else "\033[31m✗\033[0m")
            print(f"{i:>2} {mark} {q}\n      {a}")
            answers.append({"q": q, "a": a, "ok": ok, "stale": stale})
        else:
            print(f"{i:>2}   {q[:70]}{' [fact]' if 'fact' in t else ''}")
    asks = len(answers)
    out = {"type": kind, "recalled": sum(a["ok"] for a in answers), "asked": asks,
           "stale": sum(a["stale"] for a in answers), "tokens_in": used["in"], "tokens_out": used["out"],
           "cost": round((used["in"] * PRICE_IN + used["out"] * PRICE_OUT) / 1e6, 4),
           "seconds": round(time.time() - t0), "answers": answers, "model": MODEL}
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / f"{kind}-{trial}.json").write_text(json.dumps(out, indent=1))
    print(f"\n{kind}: recalled {out['recalled']}/{asks}, input tokens {used['in']:,}, cost ${out['cost']:.4f}")


RETRACT = ("correct my", "correct my earlier", "disregard", "shouldn't have said", "shouldn't have given")


def retracted(run):  # answers where the agent takes back something it said before
    return sum(any(w in a["a"].lower() for w in RETRACT) for a in run["answers"])


def score():
    print(f"{'memory':<9}{'runs':>5}{'recalled':>10}{'old fact':>9}{'took back':>10}{'input tokens/turn':>19}{'cost $/run':>11}")
    for k in TYPES:
        runs = [json.loads(f.read_text()) for f in sorted((HERE / "runs").glob(f"{k}-*.json"))]
        if runs:
            n = len(runs)
            avg = lambda key: sum(r[key] for r in runs) / n
            print(f"{k:<9}{n:>5}{avg('recalled'):>7.1f}/10{avg('stale'):>9.1f}{sum(map(retracted, runs)) / n:>10.1f}{avg('tokens_in') / 42:>19,.0f}"
                  f"{avg('cost'):>11.4f}   per run: {' '.join(str(r['recalled']) for r in runs)}")


if __name__ == "__main__":
    os.environ.pop("ANTHROPIC_BASE_URL", None)  # talk to the API directly, not a local proxy
    client = anthropic.Anthropic()
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "score":
        score()
    elif arg in TYPES:
        run(arg, sys.argv[2] if len(sys.argv) > 2 else "1")
    else:
        sys.exit(__doc__)
