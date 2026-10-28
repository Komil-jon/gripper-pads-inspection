# Why the masks look black

The three mask folders contain single-channel, 8-bit **instance IDs**, not photographs or probability maps. Zero is background. Values 1–6 identify separate components within a scene. A viewer displays value 1 at only 1/255 of maximum brightness, so a valid mask looks almost black.

Example checked on 28 October 2026, `syn_0001`:

| Folder | Values | Nonzero pixels |
| --- | --- | --- |
| all_components | 0, 1 | 57,120 |
| target_instances | 0, 1 | 57,120 |
| contact_instances | 0, 1 | 44,552 |

- `all_components` includes targets and distractors.
- `target_instances` includes only the selected fingertip designs.
- `contact_instances` uses the same IDs, but only on visible contact faces.
- IDs are local to an image. ID 1 does not always mean the same CAD design.
- All-zero contact masks are expected for hidden faces. All-zero masks are expected in empty scenes.

Keep these originals unchanged. For one object's binary mask, use `mask == instance_id`. Do not normalise the raw instance map by 255 and interpret it as foreground probabilities. Do not feed the coloured previews to training.

Create viewing copies:

```bash
python scripts/inspect_masks.py --dataset /path/to/gripper_dataset_v1/data --output /path/to/mask_previews
```

Add `--scene syn_0001` to inspect just one scene. The tool creates separate `*_colour` folders and a report of the actual values. Background stays black and each nonzero ID receives a visible colour. Viewing copies are not ground truth replacements.
