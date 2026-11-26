"""The CV version is selectable in Studio and recorded with each inspection."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station import studio as studio_module  # noqa: E402
from gripper_station.studio import Studio  # noqa: E402


class ModelSelectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        for name in ("v3", "v4", "incomplete"):
            folder = root / "weights" / name
            folder.mkdir(parents=True)
            (folder / "detector.pt").write_bytes(b"x")
            if name != "incomplete":
                (folder / "unet.pt").write_bytes(b"x")
                (folder / "installed_models.json").write_text(json.dumps({"run_id": name, "recommended_demo_confidence": .75}))
        (root / "weights" / "active.json").write_text(json.dumps({"model_dir": "v3"}))
        patcher = mock.patch.object(studio_module, "ROOT", root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.root = root
        self.studio = Studio(config=ROOT / "configs/station/fixed.example.json", output=root / "out")

    def test_lists_complete_versions_and_switches_the_active_one(self):
        self.assertEqual([v["name"] for v in self.studio.state["model_versions"]], ["v3", "v4"])
        self.studio.pipeline = object()
        self.studio.select_model("v4")
        self.assertEqual(json.loads((self.root / "weights/active.json").read_text()), {"model_dir": "v4"})
        self.assertIsNone(self.studio.pipeline)  # reloads with v4 on the next inspection
        self.assertEqual(self.studio.state["model"]["version"], "v4")
        with self.assertRaises(ValueError):
            self.studio.select_model("incomplete")


if __name__ == "__main__":
    unittest.main()
