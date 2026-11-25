# Train v4 in Colab — 4 steps

Everything Colab needs is in **one file**: `Gripper_CV_v4_bundle.zip` (439 MB: code, all four datasets, the starting model). Rebuild it any time with `python scripts/make_colab_bundle.py`; it is written to `~/Downloads/` with its SHA-256 beside it.

1. **Upload** `~/Downloads/Gripper_CV_v4_bundle.zip` to Google Drive → `My Drive/FYP/inputs/`. Use the Google account you use for Colab.
2. **Open the notebook:** colab.research.google.com → *File → Upload notebook* → `notebooks/train_v4_colab.ipynb` (a copy is also in `~/Downloads`).
3. **Runtime → Change runtime type → T4 GPU → Save**, then **Runtime → Run all**. Allow Drive access when asked. It takes about 1.5–2 hours (from v3's recorded epoch times, with about 30% more images). Keep the tab open; checkpoints are backed up to Drive as it trains.
4. When the last cell prints **DONE**, download the one file it names, `My Drive/FYP/runs/v4_<date>/Gripper_v4_results.zip`, to `~/Downloads`, and say so. The rest (installing v4, comparing all versions on the same photos, the PatchCore rebuild) happens on the Mac.

If Colab disconnects: **Run all** again. It starts a new run folder; the old one stays in Drive.

## What the notebook does

- Checks every image, mask and split in the bundle against its recorded SHA-256.
- Merges synthetic (480) + real training photos from batches 1, 2 and 3 (56 + 77 + 78), each real photo repeated 4× as sampling weight; pools the validation photos (14 hand-held + 9 station).
- Trains exactly like v3 (fresh fine-tune from the synthetic baseline, 50 epochs max, patience 12, learning rate 5e-5, detector input 768), so a v3 → v4 difference comes from the station photos.
- Chooses the U-Net checkpoint by validation contact Dice and the detector operating confidence by validation F0.5.
- Packs the two model files, the chosen confidence, training curves and the run record (with file fingerprints) into one ZIP.

It does not test anything: all versions are compared afterwards on the same photos, on one machine, including the fresh station session.
