"""same.py <a> <b>: do two runs give the same answers? Shows where the text first differs."""
import sys
a, b = sys.argv[1], sys.argv[2]
for name in ("story", "code", "maths"):
    x, y = open(f"out/{a}/{name}.txt").read(), open(f"out/{b}/{name}.txt").read()
    i = next((k for k, (p, q) in enumerate(zip(x, y)) if p != q), None)
    if i is None and len(x) == len(y):
        print(f"{name:>6}: identical ({len(x)} characters)"); continue
    i = i if i is not None else min(len(x), len(y))
    print(f"{name:>6}: same for {i} characters, then")
    print(f"        {a:>6}: ...{x[max(0, i - 30):i + 25]!r}")
    print(f"        {b:>6}: ...{y[max(0, i - 30):i + 25]!r}")
