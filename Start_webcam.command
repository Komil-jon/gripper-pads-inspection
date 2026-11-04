#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
source scripts/ensure_env.sh
# Three-stage live demo. Models: weights/active.json, else weights/. Add --model-dir/--conf to override.
exec .venv/bin/python scripts/webcam_demo.py --device auto "$@"
