#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
source scripts/ensure_env.sh
# Local HTTP API: POST a photo to http://127.0.0.1:8770/inspect, get JSON + annotated picture.
exec .venv/bin/python scripts/inspection_server.py --device auto "$@"
