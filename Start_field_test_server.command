#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
source scripts/ensure_env.sh
exec .venv/bin/python scripts/capture_server.py --host 0.0.0.0 --inspection "$@"
