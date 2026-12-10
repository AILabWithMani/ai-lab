#!/bin/bash
# dl.sh: the six model files from the video (~158 GB) from Hugging Face, into models/. Resumes after a break.
mkdir -p models && cd models
for u in \
 Qwen/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf \
 ggml-org/gpt-oss-20b-GGUF/resolve/main/gpt-oss-20b-MXFP4.gguf \
 Qwen/Qwen3-30B-A3B-GGUF/resolve/main/Qwen3-30B-A3B-Q4_K_M.gguf \
 Qwen/Qwen3-32B-GGUF/resolve/main/Qwen3-32B-Q4_K_M.gguf \
 bartowski/Llama-3.3-70B-Instruct-GGUF/resolve/main/Llama-3.3-70B-Instruct-Q4_K_M.gguf \
 ggml-org/gpt-oss-120b-GGUF/resolve/main/gpt-oss-120b-MXFP4.gguf ; do
  f=$(basename $u); echo "$(date +%T) start $f"
  until curl -sSfL -C - -o $f "https://huggingface.co/$u"; do echo retry; sleep 10; done
  echo "$(date +%T) done $f $(du -h $f|cut -f1)"
done
echo DL_DONE
