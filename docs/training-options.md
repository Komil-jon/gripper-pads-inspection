# Training approach — proposal for review
28 October 2026. No training has started and no accuracy result exists.

## Recommendation

Use a small pretrained **YOLO11n detector** to locate each target fingertip, followed by a **U-Net with an ImageNet-pretrained ResNet-18 encoder** on each crop. The U-Net can return two independent binary masks: whole component and visible contact surface. Start with the detector baseline, then add crop segmentation. This is a project-specific engineering recommendation, not a claim that this combination will outperform every alternative.

The detector needs boxes, which we can derive from the whole-component masks without losing any mask information. The second stage trains directly on the original pixel masks, including holes and disconnected visible regions. Keep each crop linked to its detected object ID. A hidden contact face has an all-zero contact target.

Because contact pixels also belong to the whole component, use two sigmoid outputs and a multilabel loss, not a single mutually exclusive softmax with “pad” and “contact” competing for the same pixel. Preserve the original integer labels; build each binary training mask using `instance_map == instance_id`, not `instance_map / 255`.

## Options

| Option | Strength for this project | Main difficulty | Role |
| --- | --- | --- | --- |
| YOLO detector + small U-Net per crop | Retains object identity; full bitmap labels; inspect localisation and boundary errors separately | Detection errors propagate; overlapping crops can include another pad | Recommended staged pipeline |
| YOLO instance segmentation | Simple fast single-model baseline; useful if deployment speed becomes important | Standard polygon labels need care with holes/disconnected regions; nested component/contact masks need separate handling | Optional fast baseline |
| Torchvision Mask R-CNN | Accepts per-instance binary masks directly; preserves the current annotation structure | Heavier model; nested predictions still need parent association; device/ROI-op support must be checked | Useful one-model comparison |

A single full-image U-Net is a simpler segmentation baseline but does not inherently keep touching/overlapping pads separate. SAM-style tools can assist real-image annotation; they do not remove the need to validate masks or demonstrate this task's trained performance.

## Important YOLO detail

Do not blindly convert both categories into ordinary YOLO segmentation labels. Ultralytics' documented `overlap_mask=True` merges masks with smaller instances drawn over larger ones, which is inappropriate for preserving the two independent nested targets. `overlap_mask=False` can keep masks separate but does not by itself solve parent association or polygon handling. Using YOLO only for boxes avoids that format issue in the recommended first stage.

YOLO11 is an established starting checkpoint, not a “latest is best” claim. Freeze the software/checkpoint version for the first benchmark before comparing another detector version. Mac training can use MPS when supported by the actual chip/macOS/PyTorch installation; otherwise choose a lab CUDA GPU or CPU for small smoke tests. No hardware speed estimate has been measured here.

## First experiments

1. Reserve the real test captures before model selection. Label a small real subset for pads and contact surfaces, including back-facing pads and confusing hardware. The existing approximately 100 photographs are not yet a labelled real training/test set.
2. Run data checks and a short detector smoke test. Fine-tune the one-class detector from pretrained weights, initially around 768-pixel inputs and batch 4, adjusting to measured memory. The configuration file is a proposal, not a finished tuned recipe.
3. Train the U-Net first with ground-truth/oracle crops. Include backside examples with no visible contact surface. Preserve aspect ratio through padding, use nearest-neighbour mask resizing, and add crop-box jitter to reduce dependence on perfect boxes.
4. Evaluate with detector-produced crops. Report the loss in mask accuracy compared with oracle crops. Test adjacent/occluded identical designs explicitly; use crop-centre/box conditioning or a predicted instance-mask prompt if masks leak onto a neighbour.
5. Compare synthetic-only, real-only, and synthetic pretraining followed by real fine-tuning using the same untouched real test set. Reuse the same architecture and training budget where a fair comparison requires it. Record failed attempts and seed/configuration details.

For cropped masks, map predictions back to original image coordinates and measure boundary errors there. Do not claim millimetre precision until camera calibration and scanner registration have been measured.

## Real-data split

Keep near-duplicate views of the same scene arrangement together. Prefer independent capture sessions and held-out physical specimens. If the same pads appear throughout the existing mixed scenes, a specimen-disjoint split may require a small new capture session using reserved pads; otherwise describe the test honestly as new scenes/sessions of known specimens. New Flexible 50A prints are also a useful material-shift test, but this is different from a matched-condition test.

The delivered 480/60/60 synthetic split shares known CAD designs and background sources. It is useful for debugging and initial model selection, not proof of performance in the lab.

## What to measure

- Detection precision/recall, missed pads and false detections on hardware-only scenes.
- Per-instance component/contact IoU and Dice; boundary error; contact area missed and excess inspection area.
- False contact predictions on hidden/backside faces.
- Results by geometry, appearance, angle, background and occlusion, not just one overall score.
- Oracle-crop versus detected-crop performance, followed by end-to-end performance.
- Inference latency and memory on the actual intended device, if edge deployment is pursued.

The main contribution need not be a new network. The controlled specimens, validated pixel labels, fair real/synthetic comparison, camera-to-laser integration and damage-versus-function experiments can provide the engineering contribution. This phase only localises parts/contact faces; it does not yet assess cracks, scratches or usability.

## Primary references checked

- Ultralytics YOLO11: https://docs.ultralytics.com/models/yolo11/
- Ultralytics segmentation label format: https://docs.ultralytics.com/datasets/segment/
- Overlapping-mask training option: https://docs.ultralytics.com/usage/cfg/
- Apple Silicon training: https://docs.ultralytics.com/modes/train/#apple-silicon-mps-training
- Torchvision Mask R-CNN implementation/API: https://github.com/pytorch/vision/blob/main/torchvision/models/detection/mask_rcnn.py
- U-Net paper: https://arxiv.org/abs/1505.04597
- Segmentation Models PyTorch U-Net API: https://smp.readthedocs.io/en/latest/models.html
