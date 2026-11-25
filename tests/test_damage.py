import importlib.util, pathlib, sys, tempfile, unittest
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

HAVE_TORCH = (
    importlib.util.find_spec("torch") is not None
    and importlib.util.find_spec("torchvision") is not None
)


def pure_numpy_module():
    # anomaly.py imports torch at module level; load only the threshold helpers.
    source = (ROOT / "src/gripper_cv/anomaly.py").read_text()
    start = source.index("def auroc(")
    namespace = {"np": np}
    exec(compile(source[start:], "anomaly_thresholds", "exec"), namespace)
    return namespace


class ThresholdTests(unittest.TestCase):
    def setUp(self):
        self.m = pure_numpy_module()

    def test_auroc(self):
        self.assertEqual(self.m["auroc"]([1, 2], [3, 4]), 1.0)
        self.assertEqual(self.m["auroc"]([3, 4], [1, 2]), 0.0)
        self.assertEqual(self.m["auroc"]([1], [1]), 0.5)
        self.assertIsNone(self.m["auroc"]([], [1]))

    def test_choose_threshold_respects_false_alarm_limit(self):
        good = [1.0, 2.0, 3.0, 4.0, 10.0]
        damaged = [5.0, 6.0, 11.0]
        strict = self.m["choose_threshold"](good, damaged, 0.0)
        self.assertGreater(strict, 10.0)
        loose = self.m["choose_threshold"](good, damaged, 0.2)
        self.assertTrue(4.0 < loose <= 5.0)
        report = self.m["threshold_report"](good, damaged, loose)
        self.assertEqual(report["good_flagged"], 1)
        self.assertEqual(report["damaged_flagged"], 3)


@unittest.skipUnless(HAVE_TORCH, "torch/torchvision not installed")
class DamageModelTests(unittest.TestCase):
    @staticmethod
    def surface(size=320, scratch=False, seed=0):
        rng = np.random.default_rng(seed)
        y, x = np.mgrid[:size, :size]
        layers = 150 + 25 * np.sin(x / 3.0)  # printed layer lines
        image = layers + rng.normal(0, 4, (size, size))
        if scratch:
            band = np.abs((y - x) - 10) < 3
            image[band & (x > 110) & (x < 230)] = 30
        image = np.clip(image, 0, 255).astype(np.uint8)
        rgb = np.stack([image] * 3, -1)
        rgb[:40] = 90  # background outside the contact surface
        mask = np.zeros((size, size), bool)
        mask[60:300, 40:290] = True
        from PIL import Image

        return Image.fromarray(rgb), mask

    def test_mask_and_coreset_helpers(self):
        import torch
        from gripper_cv.anomaly import greedy_coreset, patch_grid_mask

        mask = np.zeros((256, 256), bool)
        mask[64:192, 64:192] = True
        grid = patch_grid_mask(mask, (32, 32), erode_cells=1)
        self.assertEqual(int(grid.sum()), 14 * 14)  # 16x16 cells eroded by one
        tiny = np.zeros((256, 256), bool)
        tiny[100:110, 100:110] = True
        self.assertEqual(int(patch_grid_mask(tiny, (32, 32), 1).sum()), 1)
        points = torch.tensor([[0.0, 0], [0.1, 0], [10, 0], [10.1, 0], [0, 10]])
        chosen = set(greedy_coreset(points, 3, seed=0).tolist())
        self.assertEqual(len(chosen), 3)
        self.assertTrue({0, 1} & chosen and {2, 3} & chosen and 4 in chosen)

    def test_fit_score_save_load(self):
        from gripper_cv.anomaly import SurfaceDamageModel, surface_crop

        model = SurfaceDamageModel("resnet18", "cpu", 128, pretrained=False)
        good = []
        for seed in range(3):
            image, mask = self.surface(seed=seed)
            crop, crop_mask, _, _ = surface_crop(image, mask, 128)
            good.append((crop, crop_mask))
        model.fit(good, coreset_ratio=0.2, rotations=(0, 1))
        self.assertGreater(model.info["memory_patches"], 0)
        image, mask = self.surface(seed=9)
        normal = model.score_surface(image, mask)
        self.assertIsNotNone(normal)
        self.assertEqual(normal["heatmap"].shape, mask.shape)
        self.assertTrue(np.all(normal["heatmap"][~mask] == 0))
        self.assertIsNone(normal["normalised_score"])
        self.assertIsNone(model.score_surface(image, np.zeros_like(mask)))
        model.threshold = normal["score"] * 2
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "damage.pt"
            model.save(path)
            loaded = SurfaceDamageModel.load(path, "cpu", pretrained=False)
        self.assertEqual(loaded.threshold, model.threshold)
        self.assertEqual(tuple(loaded.memory.shape), tuple(model.memory.shape))
        # Random backbone weights differ between instances; compare memory only.
        self.assertFalse(loaded.score_surface(image, mask)["flagged"] is None)

    def test_overlay_marks_flagged_surface(self):
        import webcam_demo

        frame = np.full((100, 100, 3), 80, np.uint8)
        heat = np.zeros((100, 100), np.float32)
        heat[40:60, 40:60] = 2.0
        prediction = {
            "box": [20, 20, 80, 80],
            "damage": {"heatmap": heat, "threshold": 1.0, "score": 2.0,
                       "normalised_score": 2.0, "flagged": True},
        }
        out = webcam_demo.render_damage(frame, [prediction])
        self.assertTrue(np.all(frame == 80))
        self.assertGreater(int(out[50, 50, 2]), int(out[50, 50, 0]) + 50)
        self.assertTrue(np.all(out[5, 5] == 80))


    def test_heat_overlay_on_contact_face_with_colour_key(self):
        from gripper_cv.pipeline import render_damage, render_overlay
        frame = np.full((1600, 1200, 3), 80, np.uint8)
        body = np.zeros((1600, 1200), bool); body[400:900, 300:700] = True
        contact = np.zeros_like(body); contact[450:850, 350:650] = True
        heat = np.zeros((1600, 1200), np.float32); heat[470:830, 370:630] = 0.8; heat[600:640, 480:520] = 1.2
        prediction = {"box": [300, 400, 700, 900], "score": 0.9, "component": body, "contact": contact,
                      "damage": {"heatmap": heat, "threshold": 1.0, "score": 1.2, "normalised_score": 1.2, "flagged": True}}
        out = render_damage(render_overlay(frame, [prediction]), [prediction])
        self.assertFalse(np.array_equal(out[620, 500], out[500, 400]))  # hot spot differs from normal area
        self.assertTrue(np.all(out[200, 1000] == 80))                    # outside the pad untouched
        self.assertTrue(np.all(out[500, 400] != 80))                      # scored contact face is coloured, not tinted blue
        self.assertFalse(np.all(out[1600 - 60, 150] == 80))               # colour key drawn bottom-left


if __name__ == "__main__":
    unittest.main()
