#!/usr/bin/env python3
"""Will this model run on my machine, and how fast can it write?

For every .gguf file given:
  size      the whole file: it must fit in memory (DGX Spark: 128 GB, shared with the OS)
  per token the bytes read to write one token: every weight once, but in a mixture-of-experts
            model only the experts the router picks (expert_used_count of expert_count)
  ceiling   bandwidth / per token: the fastest it can write for one user

    python3 predict.py models/*.gguf             # DGX Spark, 273 GB/s
    python3 predict.py models/*.gguf --bw 120    # your machine's bandwidth in GB/s

Needs llama.cpp's gguf-py (pip install gguf). The token-embedding table is left out of "per token":
writing a token looks up one row of it, not the whole table.
"""
import argparse, os, sys

try:
    import gguf
except ImportError:
    sys.path.insert(0, "llama.cpp/gguf-py")   # or the copy inside a llama.cpp checkout next to this file
    import gguf


def field(r, key):
    f = r.get_field(key)
    return None if f is None else f.contents()


def per_token_bytes(tensors, used, total):
    """tensors: [(name, nbytes)]. Expert tensors (name has '_exps') count used/total of their bytes."""
    b = 0
    for name, n in tensors:
        if name.startswith("token_embd"):
            continue
        b += n * used / total if "_exps" in name else n
    return b


def read(path):
    r = gguf.GGUFReader(path)
    arch = field(r, "general.architecture")
    total = field(r, f"{arch}.expert_count") or 1
    used = field(r, f"{arch}.expert_used_count") or 1
    tensors = [(t.name, int(t.n_bytes)) for t in r.tensors]
    return arch, used, total, sum(n for _, n in tensors), per_token_bytes(tensors, used, total)


if __name__ == "__main__":
    # self-check: dense counts everything but the embedding; experts count 8 of 128
    assert per_token_bytes([("token_embd.weight", 100), ("blk.0.attn_q.weight", 10)], 1, 1) == 10
    assert per_token_bytes([("blk.0.ffn_up_exps.weight", 128), ("blk.0.attn_q.weight", 10)], 8, 128) == 18

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="+")
    ap.add_argument("--bw", type=float, default=273, help="memory bandwidth, GB/s (DGX Spark: 273)")
    ap.add_argument("--mem", type=float, default=128, help="memory, GB (DGX Spark: 128)")
    a = ap.parse_args()
    print(f"{'model':34} {'size GB':>8} {'experts':>9} {'per token GB':>13} {'ceiling tok/s':>14}")
    for p in a.models:
        arch, used, total, size, tok = read(p)
        name = os.path.basename(p).removesuffix(".gguf")
        ex = f"{used}/{total}" if total > 1 else "dense"
        fits = "" if size / 1e9 < a.mem else "  does NOT fit"
        print(f"{name:34} {size/1e9:8.1f} {ex:>9} {tok/1e9:13.2f} {a.bw/(tok/1e9):14.1f}{fits}")
    print(f"ceiling = {a.bw:g} GB/s / GB read per token (an upper bound, one user)")
