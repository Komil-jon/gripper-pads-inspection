"""Example client for inspection_server.py: send a photo, save the JSON and the annotated picture.

    python scripts/inspect_client.py photo.jpg --output outputs/client/photo
writes photo.json and photo_overlay.jpg. Uses only the Python standard library.
"""

from pathlib import Path
import argparse, base64, json, urllib.request


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("image", type=Path)
    p.add_argument("--url", default="http://127.0.0.1:8770")
    p.add_argument("--token", help="Only needed when the server runs with --host 0.0.0.0")
    p.add_argument("--output", type=Path, help="Output prefix (default: outputs/client/<image name>)")
    a = p.parse_args()
    raw = a.image.read_bytes()
    kind = "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"
    request = urllib.request.Request(f"{a.url.rstrip('/')}/inspect", data=raw, method="POST",
                                     headers={"Content-Type": kind})
    if a.token:
        request.add_header("Authorization", f"Bearer {a.token}")
    with urllib.request.urlopen(request, timeout=120) as response:
        record = json.loads(response.read())
    prefix = a.output or Path("outputs/client") / a.image.stem
    prefix.parent.mkdir(parents=True, exist_ok=True)
    picture = record.pop("overlay_jpeg_base64", None)
    if picture:
        (prefix.parent / f"{prefix.name}_overlay.jpg").write_bytes(base64.b64decode(picture))
    (prefix.parent / f"{prefix.name}.json").write_text(json.dumps(record, indent=2))
    s = record["summary"]
    print(f"{s['pads']} pads, verdict {s['verdict']}, flagged {s['surfaces_flagged']}")
    for obj in record["objects"]:
        d = obj.get("surface_damage", {})
        print(f"  #{obj['instance_id']} score {obj['detection_score']:.2f} "
              f"box {[round(v) for v in obj['detection_bbox_xyxy_px']]} "
              f"contact {obj['contact_surface']['area_px']} px  damage {d.get('status', 'off')}"
              + (f" ({d['normalised_score']:.2f}x threshold)" if d.get("normalised_score") else ""))
    print(f"Saved {prefix.parent / (prefix.name + '.json')}")


if __name__ == "__main__":
    main()
