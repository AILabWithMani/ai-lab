#!/usr/bin/env python3
"""Predict the decode (writing) speed ceiling of an LLM on your machine.

Each new token reads every weight once, so at one user:
    tokens/s  <=  memory bandwidth (GB/s)  /  model size (GB)

    python3 predict.py                                  # self-check + common machines
    python3 predict.py Qwen3-8B-Q4_K_M.gguf --bw 273     # a model file + your bandwidth
    python3 predict.py 16.4 --bw 89.6                    # or the size in GB
Standard library only. The result is an upper bound: the KV cache, kernels and the OS take some of it.
"""
import argparse, os

# Peak bandwidth, GB/s, vendor figures (sources in the README).
MACHINES = {
    "Laptop, DDR5-5600 dual channel": 89.6,
    "Apple M4": 120,
    "NVIDIA DGX Spark": 273,
    "Apple M4 Max (546 GB/s model)": 546,
    "NVIDIA RTX 4090": 1008,
    "NVIDIA H100 SXM": 3350,
}


def ceiling(bw_gbs, size_gb):
    return bw_gbs / size_gb


def size_gb(arg):
    return os.path.getsize(arg) / 1e9 if os.path.exists(arg) else float(arg)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", nargs="?", help="model file (.gguf/.safetensors) or its size in GB")
    ap.add_argument("--bw", type=float, help="your memory bandwidth in GB/s (default: show common machines)")
    a = ap.parse_args()

    assert abs(ceiling(273, 16.4) - 16.65) < 0.01  # DGX Spark, Qwen3-8B in BF16
    if not a.model:
        a.model = "16.4"
        print("self-check ok. Example: Qwen3-8B in BF16 = 16.4 GB\n")

    gb = size_gb(a.model)
    rows = {"your machine": a.bw} if a.bw else MACHINES
    print(f"model: {gb:.2f} GB read per token\n")
    print(f"{'machine':34} {'GB/s':>7} {'max tok/s':>10}")
    for name, bw in rows.items():
        print(f"{name:34} {bw:7.1f} {ceiling(bw, gb):10.1f}")
