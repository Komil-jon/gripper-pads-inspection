# Laptop camera demonstration

The supplied `Gripper_webcam_demo.zip` contains the code and both trained checkpoints from synthetic run `20261028_184429_507931`. The U-Net checkpoint has been re-saved with portable configuration values. Original Drive checkpoints are preserved.

1. Unzip the package on your Mac.
2. In Terminal, change to the extracted `Gripper_webcam_demo` folder.
3. Run `bash Start_webcam.command`.
4. Allow Camera access when macOS asks. Close other apps using the camera if it cannot open.

The launcher creates a local Python environment and installs dependencies on first use. Python 3.11 or 3.12 is recommended. First setup requires internet; ordinary inference runs locally. No frames are uploaded. Nothing is recorded unless `--save` is explicitly supplied.

The webcam dependencies require Python 3.10 or newer; the launcher automatically
selects Python 3.10-3.13. It checks an existing `.venv` before reusing it, including
when the label editor created that environment with an older Python. An incompatible
environment is preserved as `.venv.backup-<date>-<process>` before replacement;
datasets, annotations and model weights are unaffected. It only replaces the
environment after finding a compatible interpreter. Changed requirements trigger
dependency installation again.

If Terminal reports Python 3.9 or `No matching distribution found for
segmentation-models-pytorch==0.6.0`, update the project launcher and use:

```bash
conda create -n gripper-cv python=3.12 -y
conda activate gripper-cv
bash Start_webcam.command --conf 0.5
```

For another Python installation, set its executable explicitly, for example
`GRIPPER_PYTHON=/opt/homebrew/bin/python3.12 bash Start_webcam.command`.
The override selects Python when creating/replacing an incompatible environment;
an already compatible project environment is reused. Do not downgrade the pinned
segmentation package to work around Python 3.9.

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
