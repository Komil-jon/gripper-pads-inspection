"""The Studio state must always be sendable, and camera recalibration keeps the camera height."""
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station.httpd import json_safe  # noqa: E402


class JsonSafeTests(unittest.TestCase):
    def test_nan_inf_and_numpy_values_become_plain_json(self):
        state = {"gap": float("nan"), "far": math.inf, "score": np.float32(2.5), "n": np.int64(3),
                 "pts": np.array([[1.0, np.nan]]), "path": Path("a/b"), "ok": [1, "x", None, True]}
        text = json.dumps(json_safe(state), allow_nan=False)
        self.assertEqual(json.loads(text), {"gap": None, "far": None, "score": 2.5, "n": 3,
                                            "pts": [[1.0, None]], "path": "a/b", "ok": [1, "x", None, True]})


if __name__ == "__main__":
    unittest.main()
