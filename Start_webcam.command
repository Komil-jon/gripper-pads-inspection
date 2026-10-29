#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
# Keep this separate from the lighter label editor, which can use Python 3.9.
# The pinned segmentation package requires Python >=3.10. Prefer 3.12/3.11;
# limit automatic selection to the Python versions supported by this project.
compatible_python() {
  "$1" -c 'import sys; raise SystemExit(not ((3, 10) <= sys.version_info[:2] < (3, 14)))' >/dev/null 2>&1
}

if ! compatible_python "$PWD/.venv/bin/python"; then
  selected_python=""
  if [ -n "${GRIPPER_PYTHON:-}" ]; then
    if ! compatible_python "$GRIPPER_PYTHON"; then
      echo "GRIPPER_PYTHON must point to a working Python 3.10-3.13 interpreter."
      exit 1
    fi
    selected_python="$GRIPPER_PYTHON"
  else
    candidates=(python3.12 python3.11 python3.13 python3.10)
    if [ -n "${CONDA_PREFIX:-}" ]; then
      candidates+=("$CONDA_PREFIX/bin/python")
    fi
    candidates+=(/opt/homebrew/bin/python3 /usr/local/bin/python3 python3 python)
    for candidate in "${candidates[@]}"; do
      if compatible_python "$candidate"; then
        selected_python="$candidate"
        break
      fi
    done
  fi
  if [ -z "$selected_python" ]; then
    echo "The webcam demo needs Python 3.10-3.13 (3.12 recommended)."
    echo "Your existing environment has been left unchanged."
    echo "With Conda, run:"
    echo "  conda create -n gripper-cv python=3.12 -y"
    echo "  conda activate gripper-cv"
    echo "  bash Start_webcam.command"
    exit 1
  fi
  if [ -e .venv ] || [ -L .venv ]; then
    backup=".venv.backup-$(date +%Y%m%d-%H%M%S)-$$"
    mv -- .venv "$backup"
    echo "Preserved the incompatible environment as $backup"
  fi
  "$selected_python" -m venv .venv
fi

.venv/bin/python -c 'import sys; print("Webcam Python:", sys.version.split()[0], "at", sys.executable)'
if [ ! -f .venv/.demo-ready ] || \
   ! cmp -s requirements-train.txt .venv/.demo-requirements-train.txt || \
   ! cmp -s requirements-data.txt .venv/.demo-requirements-data.txt; then
  rm -f .venv/.demo-ready
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements-train.txt
  cp requirements-train.txt .venv/.demo-requirements-train.txt
  cp requirements-data.txt .venv/.demo-requirements-data.txt
  touch .venv/.demo-ready
fi
exec .venv/bin/python scripts/webcam_demo.py --detector weights/detector.pt --segmenter weights/unet.pt --device auto "$@"
