#!/usr/bin/env python3
"""Install only new V11 model files from the original CAD archive into this directory.

Never overwrites differing existing assets or copies unchanged V7 components.
Requires Python 3 standard library only. Does not commit/push automatically.
"""
from pathlib import Path
import hashlib
import sys
import zipfile

ARCHIVE_SHA256 = "05934c77a7257417df5664fb666406c42213e2fdd58768921d1c38093ede567e"
PREFIX = "FYP_GANTRY_V11_INTEGRATED_CAMERA_LASER_HEIGHT_REDRAFT/"
ROOT = Path(__file__).resolve().parent
SKIP_FOLDER = "05_UNCHANGED_REFERENCES_DO_NOT_REPRINT/"
SKIP_CAMERA = "03_CAMERA_AND_INTEGRATED_TOP/PRESERVED_V7_"
SKIP_PLATE = "02_ULTIMAKER_S3_UM3_PRINT_PLATES/PLATE_04_PRESERVED_"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 hardware/gantry_station_v11/install_assets.py /path/to/FYP_GANTRY_V11_CAMERA_CENTER_LASER_SIDE_TALL_RISERS.zip")
    archive = Path(sys.argv[1]).expanduser().resolve()
    if not archive.is_file():
        raise SystemExit(f"Archive missing: {archive}")
    actual = digest(archive.read_bytes())
    if actual != ARCHIVE_SHA256:
        raise SystemExit(f"STOP: wrong/modified V11 ZIP SHA-256: {actual}. Expected {ARCHIVE_SHA256}")
    installed = 0
    retained = 0
    hashes = []
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            n = item.filename
            if item.is_dir() or not n.startswith(PREFIX):
                continue
            relative = n[len(PREFIX):]
            if relative.startswith(SKIP_FOLDER) or relative.startswith(SKIP_CAMERA) or relative.startswith(SKIP_PLATE):
                continue
            p = Path(relative)
            if p.is_absolute() or ".." in p.parts:
                raise SystemExit(f"Invalid archive member: {relative}")
            data = z.read(item)
            dst = ROOT / p
            if dst.exists():
                if dst.read_bytes() != data:
                    raise SystemExit(f"STOP: file already exists with different content: {dst}")
                retained += 1
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
                installed += 1
            hashes.append((relative, digest(data)))
    lines = [f"{sha}  {rel}" for rel, sha in sorted(hashes)]
    (ROOT / "ASSET_SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Verified SHA256. Imported {installed} V11 files, retained {retained} identical files.")
    print("Excluded unchanged V7 STL references. Inspect git status and Cura slices before commit.")

if __name__ == "__main__":
    main()
