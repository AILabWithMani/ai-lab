#!/usr/bin/env python3
"""How much memory does an LLM need? Weights per precision + KV cache per token, and how many users fit.

    python3 kv_calc.py Qwen/Qwen3-8B
    python3 kv_calc.py unsloth/Llama-3.3-70B-Instruct --mem 121.69 --ctx 131072

Reads the model's config.json and parameter count from the Hugging Face Hub (public models; for gated ones use a
mirror or pass --params). Standard library only. Numbers are upper bounds: activations and the runtime need some too.
"""
import argparse, json, urllib.request

GiB = 2**30
BYTES = {"BF16": 2, "FP8": 1, "NVFP4": 0.5 + 1 / 16}   # NVFP4: 4 bits + one FP8 scale per 16 values = 4.5 bits

def hub(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)

def kv_bytes_per_token(cfg, kv_bytes):
    c = cfg.get("text_config", cfg)
    heads = c["num_attention_heads"]
    head_dim = c.get("head_dim") or c["hidden_size"] // heads
    layers = c["num_hidden_layers"]
    if "layer_types" in c:   # hybrid models: only full-attention layers keep a per-token cache
        layers = sum(t == "full_attention" for t in c["layer_types"])
    return 2 * layers * c.get("num_key_value_heads", heads) * head_dim * kv_bytes   # K and V, every layer

def report(model, cfg, params, mem_gib, ctx, kv_bytes):
    per_tok = kv_bytes_per_token(cfg, kv_bytes)
    per_user = per_tok * ctx
    print(f"{model}: {params/1e9:.1f}B parameters")
    print(f"KV cache: {per_tok/1024:,.0f} KiB per token, {per_user/GiB:.1f} GiB per {ctx:,}-token conversation "
          f"({'FP8' if kv_bytes == 1 else 'BF16'} cache)")
    print(f"\n{'weights':8} {'GiB':>7}  users at full context in {mem_gib} GiB")
    for name, b in BYTES.items():
        w = params * b
        users = (mem_gib * GiB - w) / per_user
        print(f"{name:8} {w/GiB:7.1f}  " + (f"{users:.1f}" if users >= 0 else "does not fit"))
    return per_tok

def demo():   # Llama 3.3 70B, offline: 80 layers, 8 KV heads, head_dim 128 -> 320 KiB/token in BF16
    cfg = {"num_hidden_layers": 80, "num_attention_heads": 64, "num_key_value_heads": 8, "hidden_size": 8192}
    assert kv_bytes_per_token(cfg, 2) == 327_680
    hybrid = dict(cfg, layer_types=["linear_attention"] * 60 + ["full_attention"] * 20)
    assert kv_bytes_per_token(hybrid, 2) == 327_680 // 4
    print("self-check ok")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", nargs="?", help="Hugging Face model id, e.g. Qwen/Qwen3-8B")
    ap.add_argument("--mem", type=float, default=120, help="GiB the GPU can use (default 120)")
    ap.add_argument("--ctx", type=int, default=32768, help="tokens per conversation (default 32768)")
    ap.add_argument("--kv", choices=["bf16", "fp8"], default="bf16", help="KV cache precision")
    ap.add_argument("--params", type=float, help="parameter count, if the Hub doesn't list it")
    a = ap.parse_args()
    if not a.model:
        demo(); raise SystemExit
    base = f"https://huggingface.co/{a.model}"
    cfg = hub(f"{base}/resolve/main/config.json")
    params = a.params or hub(f"https://huggingface.co/api/models/{a.model}")["safetensors"]["total"]
    report(a.model, cfg, params, a.mem, a.ctx, 1 if a.kv == "fp8" else 2)
