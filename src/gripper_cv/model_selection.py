"""Resolve a local matching checkpoint pair without importing ML packages."""

from pathlib import Path
import json
import platform
import subprocess
import sys


def pair_from_directory(directory):
    root = Path(directory).expanduser().resolve()
    for detector, segmenter in (
        ("detector/best.pt", "unet/best.pt"),
        ("weights/detector.pt", "weights/unet.pt"),
        ("detector.pt", "unet.pt"),
    ):
        pair = root / detector, root / segmenter
        if all(p.is_file() for p in pair):
            return pair
    raise ValueError(
        f"No complete checkpoint pair in {root}. Select an extracted run folder "
        "containing detector/best.pt and unet/best.pt, or a weights folder "
        "containing detector.pt and unet.pt."
    )


def choose_directory():
    if platform.system() == "Darwin":
        result = subprocess.run(
            ["osascript", "-e",
             'POSIX path of (choose folder with prompt "Choose a trained run folder or its weights folder")'],
            capture_output=True, text=True,
        )
        if result.returncode:
            raise ValueError("Model selection cancelled; the camera was not opened.")
        return Path(result.stdout.strip())
    if not sys.stdin.isatty():
        raise ValueError("Use --model-dir /path/to/run when no interactive terminal is available.")
    return Path(input("Path to the trained run or weights folder: ").strip().strip('\"\''))


def describe_pair(detector, segmenter):
    # The manifest is informational; explicit paths always determine the loaded pair.
    print(f"Detector: {detector}", flush=True)
    print(f"Contact model: {segmenter}", flush=True)
    if detector.parent == segmenter.parent:
        manifest = detector.parent / "installed_models.json"
        if manifest.is_file():
            try:
                data = json.loads(manifest.read_text())
                if data.get("run_id"):
                    print(f"Training run: {data['run_id']}", flush=True)
            except (OSError, ValueError):
                pass
