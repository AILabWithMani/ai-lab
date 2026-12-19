#!/bin/sh
# olla.sh: the same Qwen3.5-9B in Ollama twice: the usual GGUF tag and the MLX tag. Then: which engine Ollama started.
for m in qwen3.5:9b-q4_K_M qwen3.5:9b-nvfp4; do .venv/bin/python ollama_bench.py $m; done
grep -aoE 'using llama-server for model|starting mlx runner subprocess" model=[a-z0-9.:_-]+' ollama-serve.log | tail -2
