import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gripper_cv.model_selection import pair_from_directory, choose_directory, describe_pair


class ModelSelectionTests(unittest.TestCase):
    def test_matching_pair_layouts_and_paths_with_spaces(self):
        for layout in (("detector/best.pt", "unet/best.pt"),
                       ("weights/detector.pt", "weights/unet.pt"),
                       ("detector.pt", "unet.pt")):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory(prefix="model run ") as d:
                root = Path(d).resolve()  # macOS: /var is a link to /private/var
                for name in layout:
                    p = root / name
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(b"test fixture; never loaded")
                self.assertEqual(pair_from_directory(root), tuple(root / name for name in layout))

    def test_incomplete_pair_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "detector.pt").touch()
            with self.assertRaisesRegex(ValueError, "No complete checkpoint pair"):
                pair_from_directory(d)

    def test_does_not_mix_layouts(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "detector").mkdir()
            (root / "detector/best.pt").touch()
            (root / "unet.pt").touch()
            with self.assertRaises(ValueError):
                pair_from_directory(root)

    def test_cancelled_mac_picker_is_clear(self):
        import subprocess
        with patch("gripper_cv.model_selection.platform.system", return_value="Darwin"), \
             patch("gripper_cv.model_selection.subprocess.run", return_value=subprocess.CompletedProcess([], 1, "", "cancelled")):
            with self.assertRaisesRegex(ValueError, "cancelled"):
                choose_directory()

    def test_prints_selected_files_and_optional_run(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "installed_models.json").write_text('{"run_id":"reviewed_v2_test"}')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                describe_pair(root / "detector.pt", root / "unet.pt")
            self.assertIn("reviewed_v2_test", out.getvalue())
            self.assertIn(str(root / "detector.pt"), out.getvalue())


if __name__ == "__main__":
    unittest.main()
