"""predict.py: how many weights each model reads per new token, and the speed limit that sets on my DGX Spark.
Numbers come from each model's config.json on Hugging Face. Bytes per weight: 2 (BF16)."""
BANDWIDTH = 273  # GB/s, DGX Spark (NVIDIA spec)
VOCAB = 151936

def attention(h, heads, kv_heads, head_dim=128):
    return h * heads * head_dim * 2 + h * kv_heads * head_dim * 2   # q, o + k, v

# Qwen3-8B: 36 layers, every weight used for every token
dense = 36 * (attention(4096, 32, 8) + 3 * 4096 * 12288) + VOCAB * 4096
# Qwen3-30B-A3B: 48 layers, 128 experts per layer, the router picks 8 per token
h, expert = 2048, 3 * 2048 * 768
moe_total = 48 * (attention(h, 32, 4) + 128 * expert + h * 128) + 2 * VOCAB * h
moe_read = 48 * (attention(h, 32, 4) + 8 * expert + h * 128) + VOCAB * h

for name, total, read in [("Qwen3-8B", dense + VOCAB * 4096, dense), ("Qwen3-30B-A3B", moe_total, moe_read)]:
    gb = 2 * read / 1e9
    print(f"{name:14} total {total / 1e9:5.1f} B weights | read per token {read / 1e9:4.2f} B = {gb:4.1f} GB"
          f" | limit {BANDWIDTH} / {gb:.1f} = {BANDWIDTH / gb:4.1f} tokens/s")
