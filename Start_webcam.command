#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
if ! command -v python3 >/dev/null; then
  echo "Python 3 is missing. Install Python 3.12, then run this script again."
  exit 1
fi
if [ ! -f .venv/.demo-ready ]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements-train.txt
  touch .venv/.demo-ready
fi
exec .venv/bin/python scripts/webcam_demo.py --detector weights/detector.pt --segmenter weights/unet.pt --device auto "$@"
