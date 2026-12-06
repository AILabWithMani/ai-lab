"""lab.py: what the other scripts share: the server call, the task and the two tools (standard library only)."""
import json, os, time, urllib.request

URL = "http://localhost:8107"
WORK = os.path.realpath(os.environ.get("WORK", "work"))  # a clone of github.com/AILabWithMani/ai-lab
TASK = ("This folder holds the demo code from several videos. Read the code and write a short report: for each "
        "numbered folder, what it measures, which model it uses, and the key command. Look at the files yourself "
        "with the tools, one file at a time.")
TOOLS = [{"type": "function", "function": {"name": n, "description": d, "parameters": {"type": "object",
          "properties": {"path": {"type": "string", "description": "relative to the work folder"}}, "required": ["path"]}}}
         for n, d in [("list_dir", "List a folder."), ("read_file", "Read a text file (first 6000 characters).")]]


def tool(name, path):
    full = os.path.realpath(os.path.join(WORK, path))
    if full != WORK and not full.startswith(WORK + os.sep): return "error: outside the work folder"
    try:
        if name == "list_dir":
            return "\n".join(sorted(e + ("/" if os.path.isdir(os.path.join(full, e)) else "")
                                    for e in os.listdir(full) if e != ".git"))
        return open(full, errors="replace").read(6000)
    except OSError as e: return f"error: {e}"


def ask(messages, max_tokens):
    """one request -> (reply message, input tokens, of them already cached, seconds)"""
    body = {"model": "lab", "messages": messages, "tools": TOOLS, "temperature": 0, "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False}}
    t = time.perf_counter()
    r = json.load(urllib.request.urlopen(urllib.request.Request(URL + "/v1/chat/completions",
                  json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900))
    u = r["usage"]
    return r["choices"][0]["message"], u["prompt_tokens"], (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0, time.perf_counter() - t


def metric(name):
    """a counter from vLLM's /metrics, summed over its labels"""
    txt = urllib.request.urlopen(URL + "/metrics").read().decode()
    return sum(float(l.split()[-1]) for l in txt.splitlines() if l.startswith(name + "{") or l.startswith(name + " "))
