"""gsm8k.py: does the served model still get the maths right? All 1,319 GSM8K test questions, graded.

Greedy (temperature 0), no thinking, 64 questions at a time. The questions are downloaded once to gsm8k_test.jsonl.
Standard library only."""
import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "http://localhost:8105/v1/chat/completions"
DATA = "gsm8k_test.jsonl"
ASK = "\nSolve it step by step. On the last line write only: Answer: <number>"


def download():
    rows, base = [], "https://datasets-server.huggingface.co/rows?dataset=openai/gsm8k&config=main&split=test"
    while len(rows) < 1319:
        page = json.load(urllib.request.urlopen(f"{base}&offset={len(rows)}&length=100"))
        rows += [r["row"] for r in page["rows"]]
    with open(DATA, "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)


def number(text):
    """The answer's number: after 'Answer:' if present, else the last number in the text."""
    m = re.findall(r"Answer:\s*\$?(-?[\d,]*\.?\d+)", text) or re.findall(r"-?[\d,]*\.?\d+", text)
    return float(m[-1].replace(",", "")) if m else None


def ask(row):
    body = {"model": "qwen3-8b", "max_tokens": 1024, "temperature": 0,
            "messages": [{"role": "user", "content": row["question"] + ASK}],
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    text = json.load(urllib.request.urlopen(req))["choices"][0]["message"]["content"]
    return number(text) == float(row["answer"].split("####")[-1].replace(",", ""))


assert number("so 3 + 4 = 7\nAnswer: 1,250") == 1250 and number("it is 18 dollars") == 18  # self-check
if not os.path.exists(DATA):
    download()
rows = [json.loads(line) for line in open(DATA)]
right = done = 0
with ThreadPoolExecutor(64) as pool:
    for ok in pool.map(ask, rows):
        done, right = done + 1, right + ok
        if done % 50 == 0 or done == len(rows):
            print(f"\r{done:5d}/{len(rows)} questions   {right} right", end="", file=sys.stderr, flush=True)
print(f"\nGSM8K: {right} of {len(rows)} right = {100 * right / len(rows):.1f}%")
