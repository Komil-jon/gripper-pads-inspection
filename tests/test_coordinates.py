import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gripper_cv.coordinates import atomic_json, mask_geometry, make_record


def decode(rle):
    values = []
    for index, count in enumerate(rle["counts"]):
        values.extend([index % 2] * count)
    return np.asarray(values, bool).reshape(rle["size"], order="F")


class CoordinatesTests(unittest.TestCase):
    def test_exact_rle_preserves_holes_edges_and_empty(self):
        rng = np.random.default_rng(3)
        masks = [
            np.zeros((11, 19), bool),
            np.ones((11, 19), bool),
            rng.random((11, 19)) > 0.5,
        ]
        ring = np.ones((11, 19), bool)
        ring[2:8, 3:15] = False
        masks.append(ring)
        for mask in masks:
            geometry = mask_geometry(mask)
            np.testing.assert_array_equal(decode(geometry["mask_rle"]), mask)
            self.assertEqual(geometry["area_px"], int(mask.sum()))
        self.assertTrue(
            any(r["parent_index"] >= 0 for r in mask_geometry(ring)["contours"])
        )
        self.assertEqual(mask_geometry(masks[1])["bbox_xyxy_px"], [0, 0, 19, 11])

    def test_image_coordinates_and_no_machine_commands(self):
        body = np.zeros((10, 20), bool)
        body[2:8, 3:15] = True
        contact = np.zeros_like(body)
        contact[3:5, 4:7] = True
        record = make_record(
            [
                {
                    "box": [3, 2, 15, 8],
                    "score": 0.8,
                    "component": body,
                    "contact": contact,
                }
            ],
            (20, 10),
            {"inspection_id": "test"},
            {},
            0.5,
            0.5,
        )
        self.assertEqual(
            record["objects"][0]["contact_surface"]["centroid_xy_px"], [5.0, 3.5]
        )
        self.assertFalse(record["machine_mapping"]["laser_command_ready"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inspection.json"
            atomic_json(path, record)
            self.assertEqual(json.loads(path.read_text())["object_count"], 1)
            empty = make_record([], (20, 10), {"inspection_id": "empty"}, {}, 0.5, 0.5)
            atomic_json(path, empty)
            self.assertEqual(json.loads(path.read_text())["objects"], [])
        contact[0, 0] = True
        with self.assertRaises(ValueError):
            make_record(
                [
                    {
                        "box": [3, 2, 15, 8],
                        "score": 0.8,
                        "component": body,
                        "contact": contact,
                    }
                ],
                (20, 10),
                {"inspection_id": "bad"},
                {},
                0.5,
                0.5,
            )


if __name__ == "__main__":
    unittest.main()
