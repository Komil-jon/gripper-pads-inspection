#!/bin/bash
set -e
cd "$(dirname "$0")"
if [[ -x .venv/bin/python ]]; then
  exec .venv/bin/python scripts/station/studio_server.py --open
else
  exec python3 scripts/station/studio_server.py --open
fi
