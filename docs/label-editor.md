# Review and edit the real-image labels

The editor loads the **existing labels on all 100 photographs**. Start by checking each pad and its visible contact face. Keep correct labels; redraw or repair incorrect surfaces. No model or GPU is needed for editing.

![Local editor preview](label-editor-preview.jpg)

## Start on your Mac

1. Download/clone the latest GitHub project. Unzip the project if needed.
2. Download [Gripper_real_v1_draft_labels.zip](https://drive.google.com/file/d/1UaHSRcpRwTAr4Gf24Ch0Nh7ALPafGYkc/view?usp=drivesdk). Keep the original archive as a baseline.
3. In Terminal inside the project, run:

```bash
bash Start_label_editor.command
```

When prompted, drag that dataset ZIP (or its extracted `real_v1` folder) into Terminal and press Return. The editor opens in your browser at `http://127.0.0.1:8765`. Keep Terminal running while editing. Python 3.11/3.12 is recommended. First setup installs only NumPy and Pillow; there are no external page resources, accounts or model downloads. If the port is busy, use explicit options below.

```bash
bash Start_label_editor.command --dataset /path/to/Gripper_real_v1_draft_labels.zip --port 8766
```

If you already have the project's Python environment:

```bash
python tools/label_editor/server.py --dataset /path/to/real_v1
```

The preview screenshot contains a development-only approval tick. **Your actual dataset starts with every label unreviewed.** No development edits were applied to your original ZIP.

## Quick workflow

- Click an image thumbnail. Click a pad on the image or select its row on the right.
- If its body and contact label are correct, tick its checkbox. After checking all objects, choose **Approve image & next** (`A`) to record image approval and advance. Empty/hardware-only images can be approved too.
- To redraw a contact face: keep **Contact surface** selected, choose **Polygon** (`1`) and click around its boundary. Click the first point to close the loop. Drag points to refine; arrow keys nudge the selected point by one image pixel, Shift+arrow by ten. Press **Enter** or **Apply polygon** to commit.
- The polygon operation starts at **Replace selected region**. Choose **Add area** to keep the current mask and add another patch, or **Subtract / make a hole** to remove an enclosed region. Only the selected instance is changed.
- Brush (`2`) and eraser (`3`) repair the existing bitmap without retracing. Diameter is in original image pixels; `[` and `]` change it. Zoom in for one-pixel work.
- Surface pixels are constrained to the selected target pad body. If the body mask is wrong, switch to **Object body**, fix that first, then return to Contact surface. Changes to body ownership clear object-review ticks so affected labels are checked again.
- A hidden/back-facing contact face should have **no surface mask**. Use **Clear surface**, then approve after verifying. Do not label a mounting face as contact just to fill every object.
- Use **Add pad**, **Delete object** or the category dropdown for a missing pad, wrong instance or hardware/target mistake. A checked object must have body pixels.
- Wheel zooms around the pointer; hold Space and drag to pan; `F` fits the image. `O` hides the overlays. `Tab` cycles objects. `⌘Z`/`Ctrl+Z` undo; Shift adds redo. Undo/redo stores up to ten committed states per open image, not permanent history across restarts.
- Use notes/flags for ambiguity. Filter to unreviewed, approved or flagged images. A per-object tick alone does not approve the whole image.

Closed polygons remain vertex-editable **until you apply them**. After applying, labels are stored as exact pixel masks, preserving holes and disconnected regions. Continue with brush/eraser or trace a replacement polygon; the editor does not pretend every existing raster outline is a simple editable polygon.

## Saving and resuming

Edits autosave after a short pause to **`data/real_v1_review_edits/`** inside this project. Reopen the editor with the same project/data to resume. The header must say **Saved locally** before closing Terminal. An unapplied polygon is a draft: apply it or cancel it first. Save errors remain visible and navigation waits for saving. Conflicting edits from a second tab are rejected; use one editing tab. Keep a backup of the edits folder if moving/updating the downloaded project.

Original photos, draft masks and input ZIP are not overwritten. Export is a local browser download; there is no automatic Drive/GitHub upload. Labels do not automatically retrain a model.

## Export for training

**Export dataset** downloads **`Gripper_real_v1_reviewed.zip`**, containing all 100 original upright JPEGs, updated `all_components`, `target_instances` and `contact_instances` ID masks, regenerated COCO annotations, metadata and a `review_manifest.json`. Instance IDs remain linked across masks. Only checked objects are marked human-verified; unreviewed images stay explicitly marked as such. Approval is your review assertion, not independent metrology or a crack-severity judgement.

The existing **56 train / 14 validation / 17 test / 13 review-only** allocation is preserved. Approving a review-only image does not automatically move it into training. Do not train on validation/test photos. If their annotations change, rerun evaluation for **both** models against the same corrected version and identify that version in results; old scores used the draft labels.

To use the reviewed export in Colab without asking the assistant: upload it to `MyDrive/FYP/inputs/`, then in the comparison notebook's archive-loading cell replace the exact filename `Gripper_real_v1_draft_labels.zip` with `Gripper_real_v1_reviewed.zip`. The existing loader finds the COCO root regardless of the ZIP's root-folder name. Keep the earlier ZIP and results for provenance. Review the label-status metadata too: a partially reviewed export should not be described as entirely human-verified.

## Verification

Four backend tests cover approval/save/reopening, concurrent-revision conflicts, dimension and containment validation, original-byte preservation, dataset identity, and export consistency. A full untouched export of the actual 100-photo dataset produced 355 COCO annotations; every RLE mask round-tripped exactly and all split assignments were preserved. Browser checks used the actual images/masks through a preview fixture adapter to exercise polygon closure, vertex dragging, apply, undo, approval ticks and navigation. The Python backend was tested separately; the complete Mac launcher still needs testing on your laptop.
