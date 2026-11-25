"""Stage 3: unsupervised contact-surface damage scoring (PatchCore).

Follows PatchCore (Roth et al., "Towards Total Recall in Industrial Anomaly
Detection", CVPR 2022): locally aggregated mid-level ImageNet features, a
greedy coreset memory bank built from *undamaged* surfaces only, and
nearest-neighbour distance as the anomaly score. Two project-specific choices:

* Only patches inside the (eroded) contact-surface mask are stored or scored,
  so background, brackets and the pad outline never count as damage.
* Each good crop is also stored at 90/180/270 degree rotations, because pads
  lie on the bench in any in-plane orientation.

The output is a dissimilarity score relative to the stored normal surfaces. It
is not a crack classifier, a calibrated probability or a severity measure.
"""

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F

from .data import crop_bounds, image_tensor, letterbox, restore_probabilities

FORMAT_VERSION = 1
BACKBONES = {
    # name: (torchvision constructor, weights enum attribute, stride-8 channels, stride-16 channels)
    "wide_resnet50_2": ("wide_resnet50_2", "Wide_ResNet50_2_Weights", 512, 1024),
    "resnet18": ("resnet18", "ResNet18_Weights", 128, 256),
}


def build_backbone(name, pretrained=True):
    import torchvision.models as models

    if name not in BACKBONES:
        raise ValueError(f"Unknown backbone {name}; choose from {sorted(BACKBONES)}")
    constructor, weights_name, _, _ = BACKBONES[name]
    if pretrained:
        net = getattr(models, constructor)(weights=getattr(models, weights_name).IMAGENET1K_V1)
    else:
        # Offline development checks only: a fixed seed keeps save/load consistent.
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(0)
            net = getattr(models, constructor)(weights=None)
    net.fc = torch.nn.Identity()
    return net.eval()


class FeatureExtractor(torch.nn.Module):
    """ResNet layer2 + layer3, 3x3 local averaging, concatenated at stride 8."""

    def __init__(self, name="wide_resnet50_2", pretrained=True):
        super().__init__()
        self.net = build_backbone(name, pretrained)
        for parameter in self.net.parameters():
            parameter.requires_grad_(False)

    @torch.inference_mode()
    def forward(self, x):
        n = self.net
        x = n.maxpool(n.relu(n.bn1(n.conv1(x))))
        f2 = n.layer2(n.layer1(x))
        f3 = n.layer3(f2)
        f2 = F.avg_pool2d(f2, 3, 1, 1)
        f3 = F.avg_pool2d(f3, 3, 1, 1)
        f3 = F.interpolate(f3, size=f2.shape[-2:], mode="bilinear", align_corners=False)
        return torch.cat([f2, f3], 1)


def surface_crop(image, contact_mask, size=256, margin=0.15):
    """Crop around a full-image contact mask; return crop, crop mask, mapping, bounds."""
    contact_mask = np.asarray(contact_mask, bool)
    ys, xs = np.nonzero(contact_mask)
    if xs.size == 0:
        return None
    box = [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1]
    bounds = crop_bounds(box, *image.size, margin=margin)
    x1, y1, x2, y2 = bounds
    crop, masks, mapping = letterbox(
        image.crop(bounds), contact_mask[None, y1:y2, x1:x2], size=size
    )
    return crop, masks[0] > 0.5, mapping, bounds


def patch_grid_mask(mask, grid, erode_cells=1):
    """Feature cells mostly inside the surface, eroded away from its boundary."""
    m = torch.as_tensor(np.asarray(mask, np.float32))[None, None]
    inside = F.adaptive_avg_pool2d(m, grid) >= 0.5
    if erode_cells > 0 and inside.any():
        k = 2 * erode_cells + 1
        core = -F.max_pool2d(-inside.float(), k, 1, erode_cells) > 0.5
        # A very small or thin surface would vanish completely; keep its cells.
        if core.any():
            inside = core
    return inside[0, 0]


def greedy_coreset(features, count, projection_dim=128, seed=0):
    """Approximate k-centre selection on a random projection (PatchCore 3.2)."""
    n = features.shape[0]
    if count >= n:
        return torch.arange(n)
    generator = torch.Generator().manual_seed(seed)
    z = features
    if features.shape[1] > projection_dim:
        projection = torch.randn(
            features.shape[1], projection_dim, generator=generator
        ) / projection_dim**0.5
        z = features @ projection
    selected = [int(torch.randint(n, (1,), generator=generator))]
    nearest = torch.linalg.vector_norm(z - z[selected[0]], dim=1)
    for _ in range(count - 1):
        index = int(torch.argmax(nearest))
        selected.append(index)
        nearest = torch.minimum(nearest, torch.linalg.vector_norm(z - z[index], dim=1))
    return torch.tensor(selected)


def nearest_distance(queries, memory, chunk=4096):
    out = []
    for start in range(0, queries.shape[0], chunk):
        out.append(torch.cdist(queries[start : start + chunk], memory).min(1).values)
    return torch.cat(out) if out else queries.new_zeros(0)


def gaussian_blur(array, sigma):
    if sigma <= 0:
        return array
    radius = max(1, int(round(3 * sigma)))
    x = torch.arange(-radius, radius + 1, dtype=torch.float32)
    kernel = torch.exp(-(x**2) / (2 * sigma**2))
    kernel = kernel / kernel.sum()
    t = torch.as_tensor(array, dtype=torch.float32)[None, None]
    t = F.pad(t, (radius, radius, radius, radius), mode="replicate")
    t = F.conv2d(t, kernel.view(1, 1, 1, -1))
    t = F.conv2d(t, kernel.view(1, 1, -1, 1))
    return t[0, 0].numpy()


class SurfaceDamageModel:
    """PatchCore memory bank for undamaged contact surfaces."""

    def __init__(
        self,
        backbone="wide_resnet50_2",
        device="cpu",
        size=256,
        erode_cells=1,
        pretrained=True,
    ):
        self.backbone = backbone
        self.device = torch.device(device)
        self.size = int(size)
        self.erode_cells = int(erode_cells)
        self.extractor = FeatureExtractor(backbone, pretrained).to(self.device)
        self.memory = None
        self.threshold = None
        self.info = {}

    # ---- features -----------------------------------------------------------
    def _embed(self, crops):
        batch = torch.stack([image_tensor(c) for c in crops]).to(self.device)
        return self.extractor(batch).float().cpu()

    def surface_patches(self, crop, mask, rotations=(0,)):
        """Feature vectors of in-surface patches, optionally for rotated copies."""
        array = np.asarray(crop)
        crops, masks = [], []
        for k in rotations:
            crops.append(Image.fromarray(np.ascontiguousarray(np.rot90(array, k))))
            masks.append(np.rot90(mask, k))
        features = self._embed(crops)
        grid = features.shape[-2:]
        patches = []
        for f, m in zip(features, masks):
            keep = patch_grid_mask(m, grid, self.erode_cells)
            patches.append(f.permute(1, 2, 0)[keep])
        return torch.cat(patches)

    # ---- fitting ------------------------------------------------------------
    def fit(
        self,
        samples,
        coreset_ratio=0.1,
        max_patches=200_000,
        rotations=(0, 1, 2, 3),
        seed=0,
        progress=None,
    ):
        """samples: iterable of (crop PIL image, crop-size bool mask)."""
        bank, used = [], 0
        for crop, mask in samples:
            patches = self.surface_patches(crop, mask, rotations)
            if len(patches):
                bank.append(patches)
                used += 1
            if progress:
                progress(used)
        if not bank:
            raise ValueError("No usable contact-surface patches to build the memory bank")
        features = torch.cat(bank)
        total = features.shape[0]
        generator = torch.Generator().manual_seed(seed)
        if total > max_patches:
            features = features[torch.randperm(total, generator=generator)[:max_patches]]
        count = max(1, int(round(features.shape[0] * coreset_ratio)))
        self.memory = features[greedy_coreset(features, count, seed=seed)].contiguous()
        self.info.update(
            {
                "fit_crops": used,
                "fit_patches_before_coreset": int(total),
                "patches_after_random_cap": int(features.shape[0]),
                "memory_patches": int(self.memory.shape[0]),
                "coreset_ratio": coreset_ratio,
                "rotations_deg": [90 * k for k in rotations],
            }
        )
        return self

    # ---- scoring ------------------------------------------------------------
    def score_crop(self, crop, mask):
        """Return (image score or None, patch-score grid with NaN outside surface)."""
        if self.memory is None:
            raise RuntimeError("Damage model has no memory bank")
        features = self._embed([crop])[0]
        grid = features.shape[-2:]
        keep = patch_grid_mask(mask, grid, self.erode_cells)
        scores = torch.full(grid, float("nan"))
        if keep.any():
            distances = nearest_distance(
                features.permute(1, 2, 0)[keep].to(self.device),
                self.memory.to(self.device),
            ).cpu()
            scores[keep] = distances
            return float(distances.max()), scores.numpy()
        return None, scores.numpy()

    def score_surface(self, image, contact_mask, margin=0.15, sigma=4.0):
        """Score one full-image contact mask.

        Returns a dict with score, normalised score (score / threshold), flag and
        a full-resolution heatmap (0 outside scored cells), or None when the
        surface is empty or too small to contain a scored patch.
        """
        prepared = surface_crop(image, contact_mask, self.size, margin)
        if prepared is None:
            return None
        crop, mask, mapping, bounds = prepared
        score, grid = self.score_crop(crop, mask)
        if score is None:
            return None
        valid = np.isfinite(grid)
        dense = F.interpolate(
            torch.as_tensor(np.where(valid, grid, 0.0), dtype=torch.float32)[None, None],
            size=(self.size, self.size),
            mode="bilinear",
            align_corners=False,
        )[0, 0].numpy()
        dense = gaussian_blur(dense, sigma) * mask
        heatmap = restore_probabilities(dense[None], mapping, bounds, image.size)[0]
        heatmap *= np.asarray(contact_mask, bool)
        normalised = score / self.threshold if self.threshold else None
        return {
            "score": score,
            "threshold": self.threshold,
            "normalised_score": normalised,
            "flagged": bool(normalised is not None and normalised >= 1.0),
            "heatmap": heatmap.astype(np.float32),
            "scored_cells": int(valid.sum()),
        }

    # ---- persistence --------------------------------------------------------
    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "format_version": FORMAT_VERSION,
                "method": "PatchCore (masked contact-surface variant)",
                "backbone": self.backbone,
                "size": self.size,
                "erode_cells": self.erode_cells,
                "memory": self.memory.half(),
                "threshold": self.threshold,
                "info": self.info,
                "saved_at_utc": datetime.now(timezone.utc).isoformat(),
            },
            path,
        )

    @classmethod
    def load(cls, path, device="cpu", pretrained=None):
        # Plain tensors and primitives only, so the safe loader is used.
        state = torch.load(path, map_location="cpu", weights_only=True)
        if state.get("format_version") != FORMAT_VERSION:
            raise ValueError(f"Unsupported damage-model format in {path}")
        if pretrained is None:
            # The memory bank only matches the backbone weights it was built with.
            pretrained = (state.get("info") or {}).get("pretrained_backbone", True)
        model = cls(
            state["backbone"], device, state["size"], state["erode_cells"], pretrained
        )
        model.memory = state["memory"].float().to(model.device)
        model.threshold = state["threshold"]
        model.info = dict(state.get("info") or {})
        return model


def auroc(good, damaged):
    """Probability a damaged sample outscores a good one (ties count half)."""
    good = np.asarray(good, float)
    damaged = np.asarray(damaged, float)
    if not len(good) or not len(damaged):
        return None
    greater = (damaged[:, None] > good[None, :]).sum()
    ties = (damaged[:, None] == good[None, :]).sum()
    return float((greater + 0.5 * ties) / (len(good) * len(damaged)))


def threshold_report(good, damaged, threshold):
    good = np.asarray(good, float)
    damaged = np.asarray(damaged, float)
    caught = int((damaged >= threshold).sum())
    false_alarms = int((good >= threshold).sum())
    return {
        "threshold": float(threshold),
        "damaged_flagged": caught,
        "damaged_total": int(len(damaged)),
        "recall": caught / len(damaged) if len(damaged) else None,
        "good_flagged": false_alarms,
        "good_total": int(len(good)),
        "false_alarm_rate": false_alarms / len(good) if len(good) else None,
    }


def choose_threshold(good, damaged, max_false_alarm_rate=0.0):
    """Lowest threshold whose good-sample false-alarm rate stays within the limit.

    Lower thresholds catch more damage, so this maximises recall subject to the
    false-alarm limit. Candidate thresholds are midpoints between sorted scores.
    """
    good = np.sort(np.asarray(good, float))
    damaged = np.asarray(damaged, float)
    values = np.unique(np.r_[good, damaged])
    candidates = np.r_[values[0] - 1e-6, (values[1:] + values[:-1]) / 2, values[-1] + 1e-6]
    allowed = int(np.floor(max_false_alarm_rate * len(good) + 1e-9))
    best = None
    for t in candidates:
        if (good >= t).sum() <= allowed:
            best = t
            break
    return float(best)
