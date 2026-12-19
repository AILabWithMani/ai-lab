#!/bin/sh
# gen120.sh: one short question to gpt-oss-120b in MLX; shows MLX's memory warning, the answer's speed, or the error.
echo "GPU memory limit (iogpu.wired_limit_mb): $(sysctl -n iogpu.wired_limit_mb)   (0 = macOS default)"
.venv/bin/mlx_lm.generate --model mlx-community/gpt-oss-120b-MXFP4-Q8 --prompt "Explain what a GPU is in two sentences." \
  --max-tokens 64 2>&1 | grep -aE "WARNING|Error|Prompt:|Generation:|Peak memory" | sed -E 's/See the documentation.*//'
