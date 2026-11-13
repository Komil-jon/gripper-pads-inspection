# One local project: camera, photographs and JSON

Use the GitHub repository for all code. A separate webcam-demo project is no longer needed. Download **Code → Download ZIP**, unzip it and work inside that folder, or clone the repository. Python 3.11/3.12 is recommended. Trained checkpoints remain in your Drive run folders; they are not committed to Git history. Install one selected pair into this project's `weights/` folder once, and every interface uses that same pair.

## Setup

In Terminal inside the project:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-train.txt
python scripts/install_weights.py --detector /path/to/detector/best.pt --segmenter /path/to/unet/best.pt
```

Use only checkpoints you trust. For the original baseline, download `detector/best.pt` and `unet/best.pt` from Drive run `20261028_184429_507931`. If you already downloaded the old demo ZIP, its `weights/detector.pt` and `weights/unet.pt` can be copied with the same command. When mixed training finishes, use the **detector and U-Net from that mixed run** together; add `--replace` to deliberately switch. `weights/installed_models.json` records the chosen files and hashes. No retraining is required to run a downloaded checkpoint.

## Live camera

See [model selection](model-selection.md) for the latest reviewed-v2 weights bundle,
Finder selection with `bash Start_webcam.command --choose-model`, and loading a
different run with `--model-dir`. No checkpoint renaming is needed when selecting
an extracted Colab run folder.

```bash
python scripts/webcam_demo.py --conf 0.5
```

`d`: detector/full pipeline; `m`: show/hide masks; `q`: quit. On Mac allow Camera access for Terminal/Python. Try `--source 1` if needed. A confidence of 0.5 is a more selective demonstration starting point, **not a validated optimum**. Comparison notebook/evaluation defaults stay at 0.25 so the existing comparison remains consistent.

## Inspect a stationary scene

```bash
python scripts/inspect_image.py --camera 0 --output outputs/inspection.json --conf 0.5
```

Position the stationary parts in the preview and press **Space** to capture that displayed frame. `q`/Escape cancels. One capture produces one JSON and uniquely named source PNG/overlay JPG next to it. Run again for another inspection. This is intentionally triggered capture rather than continuous inference. A consumer can watch `inspection.json`: it is replaced atomically after all sidecars are complete, and `inspection_id` changes each capture. Old sidecars are retained; delete unused captures manually.

For an existing photograph:

```bash
python scripts/inspect_image.py --image /path/to/photo.jpg --output outputs/inspection.json
```

EXIF orientation is applied before inference. Coordinates always refer to the exported upright PNG, at full resolution, not a resized preview or the original encoded JPEG orientation. The JSON contains image dimensions/hash, checkpoint hashes, detector boxes/scores, per-instance body/contact geometry, contours with parent relationships, centroids, pixel areas and exact masks encoded as uncompressed column-major RLE. Empty scenes export `objects: []`, rather than retaining an older detection.

## Coordinate contract for the later scanner stage

- Origin: top left; x to the right, y down; units: image pixels.
- Box order: x_min, y_min, x_max, y_max. Mask-box upper bounds are exclusive. Detector boxes are continuous model outputs.
- Contours use pixel-centre coordinates; `parent_index` preserves hole/island nesting. Very small regions can be lines or single points. Exact RLE is authoritative when rasterising.
- RLE alternates background/foreground run lengths, starting with background (possibly length zero), flattened column by column. `size` is height, width.
- Centroids are mean foreground locations; they can lie outside a concave region. They are not automatically safe scan targets.
- Instance IDs belong only to that image; there is no tracking or CAD-type identification.
- Every proposed region requires review at this stage. Scores are model scores, not calibrated probabilities of correctness. A tiny false surface can still occur on an irrelevant detection.

`machine_mapping.calibrated` and `laser_command_ready` remain **false** in the
inspection record. The separate [station planner](integration/README.md) consumes
that record and can produce physical-unit plans from a supplied planar mapping;
it has a simulated acquisition backend and a separate bounded conveyor command.
There is no live scanner connection or depth estimate. Surfaces at different
heights or angles need height/pose-aware mapping or 3D registration. Validate
mapping error against a reference grid before targeting. The full visible contact
mask is an inspection region, not a crack prediction.

Development checks: 13 unit tests, including exact-mask RLE round trips and empty outputs, plus actual saved-photo inference/JSON/preview readback. Actual Mac camera capture and scanner integration still require hardware testing.

