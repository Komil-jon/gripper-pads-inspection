"""Create a smaller, orientation-correct copy for real pad annotation."""

from pathlib import Path
from PIL import Image, ImageOps
import hashlib, io, json, zipfile

def prepare_archive(source, destination, max_side=2048):
    source, destination = Path(source), Path(destination)
    if destination.exists():
        raise FileExistsError(f"{destination.name} already exists. Keep it and tell me it is ready; no need to run again.")
    records, failures = [], []
    temporary = destination.with_suffix(".partial")
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    try:
        with zipfile.ZipFile(source) as original, zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as output:
            candidates = [n for n in sorted(original.namelist()) if not n.endswith("/") and "__MACOSX" not in Path(n).parts and not Path(n).name.startswith("._") and Path(n).suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".heic", ".heif"}]
            if not candidates:
                raise ValueError("No image files found in dataset-1.zip")
            seen = {}
            for i, name in enumerate(candidates, 1):
                raw = original.read(name)
                try:
                    with Image.open(io.BytesIO(raw)) as im:
                        raw_size = list(im.size)
                        orientation = im.getexif().get(274, 1)
                        upright = ImageOps.exif_transpose(im).convert("RGB")
                        upright_size = list(upright.size)
                        upright.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
                        dest_size = list(upright.size)
                        buffer = io.BytesIO()
                        upright.save(buffer, "JPEG", quality=95, subsampling=0)
                    data = buffer.getvalue()
                    digest = hashlib.sha256(raw).hexdigest()
                    dest_name = f"images/real_{i:04d}.jpg"
                    output.writestr(dest_name, data)
                    records.append({"file_name":dest_name, "original_zip_member":name, "original_sha256":digest, "prepared_sha256":hashlib.sha256(data).hexdigest(), "raw_size":raw_size, "exif_orientation":orientation, "upright_original_size":upright_size, "prepared_size":dest_size, "duplicate_of":seen.get(digest), "label_status":"unlabelled"})
                    seen.setdefault(digest, dest_name)
                    print(f"Prepared {i}/{len(candidates)}: {Path(name).name}", flush=True)
                except Exception as exc:
                    failures.append({"original_zip_member":name, "error":str(exc)})
            manifest={"source_archive":source.name,"source_sha256":source_sha,"purpose":"Pad and visible contact-surface annotation; not microscopic crack metrology", "max_side":max_side,"image_count":len(records),"images":records,"failures":failures,"originals_preserved":True}
            output.writestr("manifest.json", json.dumps(manifest, indent=2))
        if failures:
            raise ValueError(f"{len(failures)} images failed decoding; see the partial archive manifest. Do not call this a complete dataset.")
        if temporary.stat().st_size >= 250 * 1024**2:
            raise ValueError("Prepared archive is still too large; use max_side=1536 and rerun after removing only the partial output.")
        temporary.rename(destination)
    except Exception:
        raise
    print(f"READY: {destination.name}; {len(records)} images; {destination.stat().st_size/1024**2:.1f} MiB")
    print("Original dataset-1.zip has not been changed.")
    return manifest
