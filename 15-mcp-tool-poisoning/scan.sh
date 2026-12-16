#!/bin/sh
# scan.sh: Cisco mcp-scanner (YARA rules only: local, no API key) on the clean weather server and each hidden wording.
# install once: uv tool install --python 3.13 cisco-ai-mcp-scanner   (tested with 4.8.9); run inside the venv with mcp
cd "$(dirname "$0")"
for w in -1 $(seq 0 19); do
  r=$(mcp-scanner --analyzers yara --format detailed stdio --stdio-command "$(command -v python)" \
      --stdio-args=servers.py,weather --stdio-env WORDING=$w 2>&1)
  echo "wording $w: $(echo "$r" | grep -oE '(SAFE|HIGH|MEDIUM|LOW)' | head -1)  $(echo "$r" | grep -m1 'Threat Names' | sed 's/.*Threat Names: //')"
done
