# Selecting trained models

The application code and the trained model files are separate. Downloading the
GitHub project does not download the checkpoints. No retraining is needed.

Download [Gripper_reviewed_v2_weights.zip](https://drive.google.com/file/d/1Oif9KiDRdzs866XoicWFhQSZKcJSB-d0/view).

The latest completed reviewed-label pair is from run
`reviewed_v2_20261029_170110_204609` (29 October 2026). Its detector and segmenter
must be used together. The `Gripper_reviewed_v2_weights.zip` bundle contains:

```
weights/detector.pt
weights/unet.pt
weights/installed_models.json
```

Copy that `weights` folder into the project, preserving any old weights by
renaming the old folder first. Then run `bash Start_webcam.command --conf 0.5`.
The launcher does not silently replace existing weights or download models from
a private Drive account. Download the bundle once using your own signed-in browser.

## Choose another trained run

```bash
bash Start_webcam.command --choose-model --conf 0.5
```

On Mac this opens Finder's folder picker. Choose an extracted Colab run containing
`detector/best.pt` and `unet/best.pt`, an extracted bundle containing `weights/`,
or a folder containing `detector.pt` and `unet.pt` directly. Select the extracted
folder, not the ZIP. The pair is used for this launch only; existing weights are
not overwritten. On other platforms, enter the folder path in Terminal.

You can also specify the folder or files:

```bash
bash Start_webcam.command --model-dir "/path/to/reviewed_v2_run" --conf 0.5
bash Start_webcam.command --detector "/path/to/detector/best.pt" --segmenter "/path/to/unet/best.pt"
```

`--model-dir` and `--choose-model` override the default or explicit detector/segmenter
paths as a complete pair. Both chosen paths are printed before the camera starts.
These choices apply to the webcam demo; the stationary-image tool retains its
existing explicit `--detector` and `--segmenter` options and defaults.

## Reviewed-v2 results

On the 17 corrected real test images, at confidence 0.25: detector precision 91.7%,
recall 83.0%, end-to-end contact IoU 60.1%. With ground-truth boxes the contact
IoU is 90.9%. These are same-session development results, not a generalisation
guarantee. Confidence 0.5 is a demo starting point. Although the small validation
set selected 0.75 to favour precision, that setting missed 20 of 53 test fingertips;
it is not recommended as a universal operating point.
