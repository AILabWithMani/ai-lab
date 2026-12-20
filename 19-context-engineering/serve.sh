#!/bin/sh
# Qwen3-8B (4-bit) on llama.cpp, OpenAI-compatible API on :8091, 40K context, for the context-engineering tests
cd "$(dirname "$0")"
exec bin/llama-server -m models/Qwen3-8B-Q4_K_M.gguf --port 8091 --host 127.0.0.1 -ngl 99 -fa on -c 40960 --jinja --parallel 1 --metrics
