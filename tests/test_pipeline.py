import base64, io, json, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from gripper_cv.pipeline import resolve_models, active_model_dir


def touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x")


class ModelResolutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = Path(self.tmp.name) / "weights"
        for name in ["detector.pt", "unet.pt", "v3/detector.pt", "v3/unet.pt"]:
            touch(self.w / name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_root_weights_without_active_marker(self):
        c = resolve_models(weights=self.w)
        self.assertEqual(c.detector, self.w.resolve() / "detector.pt")
        self.assertEqual(c.conf, 0.5)
        self.assertIsNone(c.damage)

    def test_active_marker_selects_folder_and_recommended_confidence(self):
        (self.w / "active.json").write_text(json.dumps({"model_dir": "v3"}))
        (self.w / "v3/installed_models.json").write_text(json.dumps(
            {"run_id": "v3_run", "recommended_demo_confidence": 0.75}))
        c = resolve_models(weights=self.w)
        self.assertEqual(c.folder, (self.w / "v3").resolve())
        self.assertEqual((c.conf, c.run_id), (0.75, "v3_run"))
        self.assertEqual(resolve_models(weights=self.w, conf=0.3).conf, 0.3)

    def test_damage_model_prefers_model_folder_then_root(self):
        (self.w / "active.json").write_text(json.dumps({"model_dir": "v3"}))
        touch(self.w / "damage.pt")
        self.assertEqual(resolve_models(weights=self.w).damage, self.w / "damage.pt")
        touch(self.w / "v3/damage.pt")
        self.assertEqual(resolve_models(weights=self.w).damage.resolve(), (self.w / "v3/damage.pt").resolve())
        self.assertIsNone(resolve_models(weights=self.w, use_damage=False).damage)

    def test_broken_active_marker_falls_back_to_root(self):
        (self.w / "active.json").write_text(json.dumps({"model_dir": "missing"}))
        self.assertEqual(active_model_dir(self.w), self.w.resolve())


class ServerParsingTests(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        stream = io.BytesIO()
        Image.new("RGB", (40, 30), (120, 10, 10)).save(stream, format="JPEG")
        self.jpeg = stream.getvalue()

    def test_raw_and_json_bodies(self):
        from inspection_server import parse_body
        image, rid, include = parse_body("image/jpeg", self.jpeg)
        self.assertEqual((image.size, rid, include), ((40, 30), None, None))
        body = json.dumps({"image_base64": "data:image/jpeg;base64," + base64.b64encode(self.jpeg).decode(),
                           "request_id": "r1", "include_overlay": False}).encode()
        image, rid, include = parse_body("application/json", body)
        self.assertEqual((image.size, rid, include), ((40, 30), "r1", False))

    def test_rejects_non_images(self):
        from inspection_server import parse_body
        with self.assertRaises(ValueError):
            parse_body("image/jpeg", b"not an image")


if __name__ == "__main__":
    unittest.main()
