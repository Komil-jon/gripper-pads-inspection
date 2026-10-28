import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from PIL import Image
from gripper_cv.data import letterbox, restore_probabilities, crop_bounds
from gripper_cv.metrics import counts, scores, box_iou
from gripper_cv.model import segmentation_loss
import torch


class CVDataTests(unittest.TestCase):
    def test_nested_masks_and_holes_survive_resize(self):
        body = np.ones((20, 40), np.uint8)
        body[8:12, 18:22] = 0
        contact = body.copy()
        contact[:5] = 0
        image = Image.new("RGB", (40, 20))
        _, m, meta = letterbox(image, np.stack([body, contact]), 80)
        self.assertFalse(np.any((m[1] > 0) & (m[0] == 0)))
        self.assertEqual(m[0, 40, 40], 0)

    def test_restore_coordinates(self):
        _, _, meta = letterbox(Image.new("RGB", (40, 20)), size=80)
        pr = np.zeros((2, 80, 80), np.float32)
        pr[:, 20:60, :] = 1.0
        out = restore_probabilities(pr, meta, (10, 15, 50, 35), (100, 80))
        self.assertEqual(out.shape, (2, 80, 100))
        self.assertEqual(int(out[0].sum()), 800)
        self.assertEqual(out[0, 15, 10], 1)
        self.assertEqual(out[0, 14, 10], 0)

    def test_crop_clips_to_image(self):
        self.assertEqual(crop_bounds([-5, -2, 20, 30], 100, 100, 0.1), (0, 0, 23, 34))

    def test_empty_target_loss_finite_and_backward(self):
        x = torch.zeros(2, 2, 16, 16, requires_grad=True)
        y = torch.zeros_like(x)
        loss = segmentation_loss(x, y)
        self.assertTrue(torch.isfinite(loss))
        loss.backward()
        self.assertTrue(torch.isfinite(x.grad).all())

    def test_missing_and_spurious_pixels_counted(self):
        p = np.array([True, False, True])
        g = np.array([True, True, False])
        self.assertEqual(counts(p, g).tolist(), [1, 1, 1])
        self.assertEqual(scores(counts(p, g))["dice"], 0.5)
        self.assertEqual(box_iou([0, 0, 2, 2], [0, 0, 2, 2]), 1.0)


if __name__ == "__main__":
    unittest.main()
