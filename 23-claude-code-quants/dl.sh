#!/bin/sh
cd ~/ai-lab-demo/23
for q in UD-Q2_K_XL UD-Q3_K_XL Q8_0; do
  HF_HUB_DISABLE_XET=1 ~/dgx-coding-lab/.venv/bin/hf download unsloth/Qwen4-35B-A3B-GGUF --include "$q/*" --local-dir models/Qwen4-35B-A3B-GGUF || exit 1
done
echo ALL DONE
