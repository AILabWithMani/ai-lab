"""ask.py: what a tool call really is. One question and one tool, three views of the same exchange:
  1. the text the model actually reads (vLLM applies the model's chat template: the tool is just text in the prompt)
  2. the text the model writes back (raw, before any parsing)
  3. what your code receives from the OpenAI-style API (vLLM's tool parser turned that text into a tool call)

    python3 ask.py http://localhost:8109 "Find the area of a triangle with base 10 and height 5."
"""
import json, sys
from urllib.request import Request, urlopen

TOOL = {"type": "function", "function": {
    "name": "calculate_triangle_area", "description": "Calculate the area of a triangle given its base and height.",
    "parameters": {"type": "object", "properties": {"base": {"type": "number"}, "height": {"type": "number"}},
                   "required": ["base", "height"]}}}


def post(base, path, body):
    req = Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urlopen(req, timeout=120))


def main(base, question):
    msgs = [{"role": "user", "content": question}]
    kw = {"chat_template_kwargs": {"enable_thinking": False}}
    toks = post(base, "/tokenize", {"model": "lab", "messages": msgs, "tools": [TOOL], "add_generation_prompt": True, **kw})
    prompt = post(base, "/detokenize", {"model": "lab", "tokens": toks["tokens"]})["prompt"]
    print("== 1. what the model reads ==\n" + prompt)
    raw = post(base, "/v1/completions", {"model": "lab", "prompt": prompt, "max_tokens": 200, "temperature": 0})
    print("== 2. what the model writes ==\n" + raw["choices"][0]["text"].strip())
    msg = post(base, "/v1/chat/completions", {"model": "lab", "messages": msgs, "tools": [TOOL], "temperature": 0,
                                              "max_tokens": 200, **kw})["choices"][0]["message"]
    print("== 3. what your code gets ==\n" + json.dumps(msg["tool_calls"], indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:])
