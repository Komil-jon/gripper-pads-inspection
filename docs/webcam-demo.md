# Laptop camera demonstration

All demo code is in the main GitHub project. Follow [one-project setup](local-project.md) to install a selected pair of checkpoints into `weights/`. A separate demo ZIP is optional and no longer the recommended workflow.

1. Download/clone the repository and install the weights as described above.
2. In Terminal inside that project, run `bash Start_webcam.command --conf 0.5`.
3. Allow Camera access when macOS asks. Close other apps using the camera if it cannot open.

The launcher creates a local Python environment and installs dependencies on first use. Python 3.11 or 3.12 is recommended. First setup requires internet; ordinary inference runs locally. No frames are uploaded. Nothing is recorded unless `--save` is explicitly supplied.

The window shows detector boxes/confidence, blue predicted fingertip masks and orange predicted contact surfaces. Press **d** for detector-only/full-pipeline mode, **m** for masks, **q** or Escape to quit. The millisecond readout is measured inference time, not camera capture FPS. This does not detect scratches/cracks or assess condition.

From an existing repository environment:

```bash
python scripts/webcam_demo.py --detector /path/to/detector/best.pt --segmenter /path/to/unet/best.pt --device auto
```

On Apple Silicon, `auto` selects MPS when available. To change camera, add `--source 1`. To process a saved local video without a window:

```bash
python scripts/webcam_demo.py --detector weights/detector.pt --segmenter weights/unet.pt --source clip.mp4 --no-window --save annotated.mp4
```

For live footage, a recording uses the camera's declared frame rate. If inference is slower, playback duration may differ from wall time; no real-time recording-rate guarantee is made. Camera availability, GUI interaction and actual M4 throughput must be checked on the laptop. Development validation uses saved-video inference on CPU, not the user's camera.
