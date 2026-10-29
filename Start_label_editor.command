#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
.venv/bin/python -m pip install -r requirements-data.txt
if [ "$#" -eq 0 ]; then
  printf 'Drag the Gripper_real_v1_draft_labels.zip file (or real_v1 folder) here, then press Return: '
  IFS= read -r dataset_path
  dataset_path="${dataset_path#\'}"; dataset_path="${dataset_path%\'}"
  dataset_path="${dataset_path#\"}"; dataset_path="${dataset_path%\"}"
  # Finder drag-and-drop escapes spaces with backslashes. Resolve only that escape.
  dataset_path="${dataset_path//\\ / }"
  exec .venv/bin/python tools/label_editor/server.py --dataset "$dataset_path"
fi
exec .venv/bin/python tools/label_editor/server.py "$@"
