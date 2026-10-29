import importlib.util, pathlib, pickle, sys, unittest
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gripper_cv.checkpoints import _loads

spec = importlib.util.spec_from_file_location("webcam", ROOT / "scripts/webcam_demo.py")
webcam = importlib.util.module_from_spec(spec)
spec.loader.exec_module(webcam)


class DemoTests(unittest.TestCase):
    def test_pathlib_private_module_compatibility(self):
        raw = pickle.dumps(pathlib.Path("/tmp/example"), protocol=0)
        changed = raw.replace(b"cpathlib\n", b"cpathlib._local\n")
        self.assertEqual(_loads(changed), pathlib.Path("/tmp/example"))

    def test_overlay_keeps_source_and_colours_masks(self):
        frame = np.full((200, 200, 3), 80, dtype=np.uint8)
        body = np.zeros((200, 200), bool)
        body[80:160, 30:170] = True
        contact = np.zeros_like(body)
        contact[100:140, 70:130] = True
        out = webcam.render_overlay(
            frame,
            [
                {
                    "box": [20, 70, 180, 170],
                    "score": 0.8,
                    "component": body,
                    "contact": contact,
                }
            ],
        )
        self.assertTrue(np.all(frame == 80))
        self.assertGreater(int(out[90, 90, 0]), int(out[90, 90, 2]))
        self.assertGreater(int(out[120, 90, 2]), int(out[120, 90, 0]))


if __name__ == "__main__":
    unittest.main()
