#!/usr/bin/env python3
"""check_formula.py: does the sticky-note rule predict what llama.cpp really allocated?

KV cache (the conversation) = 2 (K and V) x layers x KV heads x head size x 2 bytes (16-bit) x tokens.
gpt-oss: half its layers only look back 128 tokens (sliding window), so they keep a fixed few tokens, not all of them.
(llama.cpp keeps window + one 512-token batch, padded to 768, so measured is 15-23 MiB above this formula.)
Weights = parameters x bits per weight / 8. Layer numbers come from each model's own config.json (configs.txt).
  python3 check_formula.py results-dryrun-2026-12-17.csv
"""
import csv, sys

# model file -> (layers, kv_heads, head_dim, sliding layers, window, params in billions from the model card)
ARCH = {
    "Qwen3-0.6B": (28, 8, 128, 0, 0, 0.6), "Qwen3-4B": (36, 8, 128, 0, 0, 4.0),
    "Qwen3-8B": (36, 8, 128, 0, 0, 8.2), "Qwen3-14B": (40, 8, 128, 0, 0, 14.8),
    "Qwen3-32B": (64, 8, 128, 0, 0, 32.8), "Qwen3-30B-A3B": (48, 4, 128, 0, 0, 30.5),
    "gpt-oss-20b": (24, 8, 64, 12, 128, 21), "gpt-oss-120b": (36, 8, 64, 18, 128, 117),
    "Llama-3.3-70B-Instruct": (80, 8, 128, 0, 0, 70.6),
}
MiB = 2**20


def kv_mib(layers, kvh, hd, swa, win, ctx):
    per_tok_layer = 2 * kvh * hd * 2
    return ((layers - swa) * ctx + swa * min(ctx, win)) * per_tok_layer / MiB


def arch(name):
    return next(v for k, v in ARCH.items() if name.startswith(k + "-"))


assert kv_mib(36, 8, 128, 0, 0, 32768) == 4608  # Qwen3-8B at 32K, the number llama.cpp printed

if __name__ == "__main__":
    print(f"{'model':32} {'ctx':>6} {'KV measured':>11} {'KV formula':>10} {'bits/weight':>11}")
    for r in csv.DictReader(open(sys.argv[1])):
        if not r["kv_mib"]:
            continue
        L, h, d, s, w, p = arch(r["model"])
        f = kv_mib(L, h, d, s, w, int(r["ctx"]))
        bpw = int(r["weights_mib"]) * MiB * 8 / (p * 1e9)
        print(f"{r['model']:32} {r['ctx']:>6} {int(r['kv_mib']):>11} {f:>10.0f} {bpw:>11.2f}")
