# Three-stage inspection: webcam, JSON and HTTP API

One pipeline (`src/gripper_cv/pipeline.py`) runs everywhere:

1. **Detector (YOLO)** finds each pad.
2. **U-Net** segments the pad body and its contact surface.
3. **PatchCore damage** (when `damage.pt` exists) scores each contact surface against stored undamaged surfaces. It produces a red heatmap and an OK/CHECK label.

## One-time model setup

Everything lives inside the project:

```bash
cd ~/gripper-pads-inspection
python3 scripts/install_weights.py --run-dir runs/v3_20261103_215402_853144 --name v3 \
    --damage runs/damage_20261104_005919/damage.pt --activate
```

This writes `weights/v3/` (detector, U-Net, damage model and the recommended confidence 0.75) and `weights/active.json`, which makes v3 the default everywhere. The older reviewed-v2 pair stays in `weights/`.

- Switch models with `python3 scripts/install_weights.py --activate v3`, or `--activate root` for reviewed-v2.
- Add a damage model later with `python3 scripts/install_weights.py --name v3 --damage path/to/damage.pt`.

## 1. Live webcam

```bash
bash Start_webcam.command
```

| Key | Action |
|---|---|
| **s** | Save the current frame as JSON + source picture + overlay to `outputs/webcam/` |
| x | Damage stage on/off |
| d | Detector only / full pipeline |
| m | Masks on/off |
| + / − | Change detector confidence by 0.05 |
| q / Esc | Quit |

Overrides: `--model-dir weights/v3`, `--conf 0.6`, `--no-damage`, `--source 1` (another camera) or `--source clip.mp4`.

## 2. One photo or one camera frame → JSON + pictures

```bash
python3 scripts/inspect_image.py --image photo.jpg --output outputs/photo.json
python3 scripts/inspect_image.py --camera 0 --output outputs/frame.json   # Space captures
```

This writes `photo.json`, plus `photo_<id>_source.png` (the exact frame the coordinates refer to) and `photo_<id>_overlay.jpg`.

## 3. Local HTTP API (programmable interface)

```bash
bash Start_inspection_server.command          # http://127.0.0.1:8770, this Mac only
```

Send a picture, get JSON (with the annotated picture inside):

```bash
curl -s -X POST --data-binary @photo.jpg -H 'Content-Type: image/jpeg' \
     http://127.0.0.1:8770/inspect > result.json
python3 scripts/inspect_client.py photo.jpg     # same, and saves outputs/client/photo.json + photo_overlay.jpg
```

From your own Python code:

```python
import base64, json, urllib.request
raw = open("photo.jpg", "rb").read()
req = urllib.request.Request("http://127.0.0.1:8770/inspect", data=raw,
                             headers={"Content-Type": "image/jpeg"})
result = json.loads(urllib.request.urlopen(req).read())
print(result["summary"]["verdict"])                       # surfaces_ok / check_surface / no_pads ...
open("overlay.jpg", "wb").write(base64.b64decode(result["overlay_jpeg_base64"]))
```

Or skip HTTP and call the pipeline directly:

```python
import sys; sys.path.insert(0, "src")
from PIL import Image
from gripper_cv.pipeline import InspectionPipeline
pipeline = InspectionPipeline.from_args()                 # active models
record, overlay_bgr = pipeline.inspect(Image.open("photo.jpg").convert("RGB"))
```

| Request option | Effect |
|---|---|
| raw `image/jpeg` or `image/png` body | the picture |
| JSON `{"image_base64": ..., "request_id": ..., "include_overlay": false}` | same, with an ID echoed back |
| `?overlay=0` | omit `overlay_jpeg_base64` |
| `?save=1` | also write source/overlay/JSON to `outputs/api/` |
| `GET /health` | models, stages, confidence, damage threshold |

`--host 0.0.0.0` exposes it on the LAN (for example to the phone). It then prints a bearer token, which must be sent as `Authorization: Bearer <token>`.

## JSON contents (all three entry points)

- `summary`: `pads`, `stages`, `surfaces_flagged` / `surfaces_within_normal` / `surfaces_not_scored`, and `verdict`: `no_pads`, `surfaces_ok`, `check_surface`, `detected_only` (no damage model) or `incomplete`.
- `objects[]`: `detection_score` and `detection_bbox_xyxy_px`. `body` and `contact_surface` each give area, box, centroid, contours and exact RLE mask. `surface_damage` gives status, score, threshold, normalised score, heatmap peak and the region above threshold (RLE + contours).
- `image`: picture file names and SHA-256. `model`: file names, hashes and damage threshold source. `coordinate_system`, `limitations`, `inference_seconds`.
- All API coordinates are image pixels (`machine_mapping.calibrated = false`). The separate [station planner](integration/README.md) can consume this JSON and map a pad silhouette using a supplied, independently checked planar calibration; live scanner acquisition remains pending.

The damage threshold is provisional until damaged prints are photographed and `evaluate_damage.py --set-threshold` is run (see [surface-damage.md](surface-damage.md)).
