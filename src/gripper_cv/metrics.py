import numpy as np


def counts(pred, target):
    return np.array(
        [(pred & target).sum(), (pred & ~target).sum(), (~pred & target).sum()],
        dtype=np.int64,
    )


def scores(c):
    tp, fp, fn = map(int, c)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "iou": tp / (tp + fp + fn) if tp + fp + fn else None,
        "dice": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
    }


def box_iou(a, b):
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    aa = max(0, a[2] - a[0]) * max(0, a[3] - a[1])
    bb = max(0, b[2] - b[0]) * max(0, b[3] - b[1])
    return inter / (aa + bb - inter) if aa + bb > inter else 0.0
