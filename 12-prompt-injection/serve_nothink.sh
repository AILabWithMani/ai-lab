#!/bin/sh
# serve_nothink.sh <hf model>: serve.sh with Qwen3 thinking off by default (AgentDojo sends no chat_template_kwargs)
cd ~/ai-lab-demo/12
EXTRA='--default-chat-template-kwargs {"enable_thinking":false}' sh serve.sh "$1"
