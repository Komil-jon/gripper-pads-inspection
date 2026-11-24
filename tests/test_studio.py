import copy
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gripper_cv.coordinates import make_record
from gripper_station.conveyor import SerialConveyor
from gripper_station.httpd import create_server
from gripper_station.planning import move_spec
from gripper_station.studio import Studio, StationBusy
from gripper_station.surface import analyse, import_profiles, normalise_profiles


def profile(sequence=0, s=0, simulated=False):
    return {"sequence": sequence, "t_mm": [0, 1, 2], "z_mm": [s, s+1, s+2],
            "valid": [True, True, True], "belt_travel_mm": s, "time_s": s/5, "simulated": simulated}


class SurfaceTests(unittest.TestCase):
    def test_plane_statistics_and_sequence_gaps(self):
        data = normalise_profiles([profile(0, 0), profile(2, 1), profile(3, 2)])
        result = analyse(data)["summary"]
        self.assertAlmostEqual(result["plane_rms_mm"], 0)
        self.assertEqual(result["missing_sequences"], 1)
        self.assertEqual(result["verdict"], "check_data")
        self.assertEqual(result["provenance"], "imported_unverified")

    def test_invalid_samples_preserved_but_excluded(self):
        a, b = profile(0, 0), profile(1, 1)
        a["z_mm"][1] = None
        a["valid"][1] = False
        data = normalise_profiles([a, b])
        result = analyse(data)["summary"]
        self.assertIsNone(data[0]["z_mm"][1])
        self.assertEqual(result["valid_points"], 5)
        self.assertAlmostEqual(result["valid_percent"], 500/6)
        self.assertEqual(result["verdict"], "check_data")

    def test_bad_geometry_and_mixed_provenance_rejected(self):
        for payload in ([profile(0), profile(0)], [profile(0), profile(1, simulated=True)],
                        [{**profile(), "t_mm": [1]}], [{**profile(), "z_mm": [1, float("nan"), 3]}]):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                normalise_profiles(payload)

    def test_json_single_line_jsonl_and_csv(self):
        self.assertEqual(len(import_profiles(json.dumps(profile()).encode(), "profiles.jsonl")), 1)
        raw = "sequence,t_mm,z_mm,belt_travel_mm,valid\n0,0,1,0,true\n0,1,,0,false\n1,0,2,1,true\n1,1,3,1,true\n"
        rows = import_profiles(raw.encode(), "scan.csv")
        self.assertEqual(rows[0]["valid"], [True, False])
        self.assertIsNone(rows[0]["z_mm"][1])
        self.assertEqual(analyse(rows)["summary"]["profile_count"], 2)

    def test_profile_index_not_mislabelled_as_mm(self):
        data = [profile(0), profile(1)]
        for p in data:
            p.pop("belt_travel_mm")
        result = analyse(normalise_profiles(data))["summary"]
        self.assertEqual(result["longitudinal_units"], "profile_index")
        self.assertIsNone(result["plane_rms_mm"])

    def test_pad_envelope_statistics_exclude_background(self):
        rows = [{"sequence": i, "belt_travel_mm": i, "t_mm": [0, 1, 2, 3], "z_mm": [0, 3, 3, 0]} for i in range(3)]
        result = analyse(normalise_profiles(rows), [.5, 2.5, 0, 2])["summary"]
        self.assertEqual(result["median_height_mm"], 3)
        self.assertEqual(result["geometry_points"], 6)
        self.assertEqual(result["valid_points"], 12)
        self.assertAlmostEqual(result["plane_rms_mm"], 0)

    def test_spatial_downsampling_keeps_all_transverse_columns(self):
        rows = [{"sequence": i, "belt_travel_mm": i, "t_mm": list(range(33)), "z_mm": [0]*33} for i in range(1000)]
        result = analyse(normalise_profiles(rows))
        self.assertLessEqual(len(result["points"]), 8000)
        self.assertEqual({p[0] for p in result["points"]}, set(range(33)))


class FakePipeline:
    choice = SimpleNamespace(folder=Path("test-v3"))
    conf = .9
    damage = None
    offset_x = 0

    def inspect(self, image, source):
        w, h = image.size
        body = np.zeros((h, w), bool)
        body[h//3:h//2, w//3+self.offset_x:w//2+self.offset_x] = True
        predictions = [{"component": body, "contact": body.copy(), "box": [w//3, h//3, w//2, h//2], "score": .9}]
        record = make_record(predictions, image.size, {"inspection_id": "fake", **source}, {}, .9, .5)
        record["summary"] = {"pads": 1, "verdict": "detected_only"}
        record["inference_seconds"] = .01
        return record, np.asarray(image)[:, :, ::-1].copy()


class FakeBelt:
    def __init__(self, fail=False):
        self.moves, self.stopped, self.closed, self.fail = [], False, False, fail

    def move(self, spec, **kwargs):
        self.moves.append(spec)
        if self.fail:
            raise RuntimeError("Disconnected")
        kwargs.get("on_progress", lambda _: None)(1)
        return {"pulses_emitted": spec["pulses"], "position_feedback": "unavailable"}

    def stop(self):
        self.stopped = True

    def close(self):
        self.closed = True


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.studio = Studio(output=Path(self.temporary.name), pipeline_factory=FakePipeline)

    def tearDown(self):
        self.studio.close()
        self.temporary.cleanup()

    def test_demo_uses_pipeline_but_never_opens_hardware(self):
        self.studio.demo()
        self.assertEqual(self.studio.state["model"]["name"], "test-v3")
        self.assertTrue(self.studio.plan["simulation_only"])
        self.assertIsNone(self.studio.conveyor)
        self.assertEqual(self.studio.record["object_count"], 1)

    def test_simulation_run_and_saved_vision_are_exportable(self):
        self.studio.demo()
        with patch.object(self.studio, "animate_move"):
            self.studio.cycle()
        run_id = self.studio.state["run_id"]
        folder = self.studio.run_folder(run_id)
        self.assertTrue((folder / "source.png").exists())
        self.assertTrue((folder / "profiles.jsonl").exists())
        manifest = json.loads((folder / "manifest.json").read_text())
        self.assertFalse(manifest["hardware_commands_sent"])
        self.assertTrue(manifest["summary"]["simulated"])
        self.assertIsNone(self.studio.plan)
        self.studio.save_observation()
        self.assertEqual(len(self.studio.list_runs()), 2)
        self.studio.load_run(run_id)
        self.assertTrue(self.studio.analysis["summary"]["simulated"])

    def test_interrupted_scan_does_not_appear_as_a_completed_run(self):
        from gripper_station.acquisition import simulate_scan
        self.studio.demo()
        def interrupted(plan, folder):
            manifest = simulate_scan(plan, folder)
            self.studio.cancel.set()
            return manifest
        with patch.object(self.studio, "animate_move"), patch("gripper_station.studio.simulate_scan", side_effect=interrupted):
            self.studio.cycle()
        self.assertEqual(self.studio.list_runs(), [])
        manifests = list(self.studio.runs.glob("*/manifest.json"))
        self.assertEqual(json.loads(manifests[0].read_text())["status"], "stopped")

    def test_camera_hold_does_not_replace_the_inspected_frame_with_new_preview_frames(self):
        class Capture:
            count = 0
            def isOpened(self): return True
            def set(self, *_): return True
            def release(self): pass
            def read(self):
                self.count += 1
                return True, np.full((720, 1280, 3), self.count % 255, np.uint8)
        device = Capture()
        with patch("gripper_station.studio.cv2.VideoCapture", return_value=device):
            self.studio.start_camera(live=False)
            deadline = time.monotonic() + 2
            while getattr(self.studio, "camera_frame", None) is None and time.monotonic() < deadline:
                time.sleep(.01)
            self.studio.capture()
            held = self.studio.state["camera"]["frame_version"]
            count = device.count
            time.sleep(.3)
            self.assertGreater(device.count, count)
            self.assertEqual(self.studio.state["camera"]["frame_version"], held)
            self.studio.disconnect_camera()

    def test_hardware_mode_cannot_run_fake_acquisition_or_unmeasured_moves(self):
        self.studio.set_mode("hardware")
        with self.assertRaises(ValueError):
            self.studio.cycle()
        with self.assertRaises(ValueError):
            self.studio.move(move_spec(1, 2, 10, 40))

    def test_hardware_receipt_does_not_claim_measured_position_and_plan_invalidates(self):
        self.studio.set_mode("hardware")
        self.studio.conveyor = FakeBelt()
        self.studio.config["conveyor"]["calibrated"] = True
        self.studio.move(move_spec(1, 2, 10, 40))
        self.assertIsNone(self.studio.state["conveyor"]["position_mm"])
        self.assertFalse(self.studio.state["conveyor"]["position_known"])
        self.assertEqual(self.studio.state["conveyor"]["last_receipt"]["pulses_emitted"], 40)
        self.assertIsNone(self.studio.plan)

    def test_failed_motion_invalidates_connection_and_position(self):
        self.studio.set_mode("hardware")
        belt = self.studio.conveyor = FakeBelt(fail=True)
        self.studio.config["conveyor"]["calibrated"] = True
        with self.assertRaisesRegex(RuntimeError, "Disconnected"):
            self.studio.move(move_spec(1, 2, 10, 40))
        self.assertTrue(belt.closed)
        self.assertIsNone(self.studio.conveyor)
        self.assertFalse(self.studio.state["conveyor"]["position_known"])

    def test_hardware_position_rejects_old_capture_and_missing_stop_line(self):
        self.studio.set_mode("hardware")
        self.studio.conveyor = FakeBelt()
        self.studio.config["camera"]["calibrated"] = True
        self.studio.config["conveyor"]["calibrated"] = True
        self.studio.inspect(Image.new("RGB", (1280, 720)), "camera_capture")
        self.studio.inspected_at -= 31
        with self.assertRaisesRegex(ValueError, "fresh stationary"):
            self.studio.position()
        self.studio.inspect(Image.new("RGB", (1280, 720)), "camera_capture")
        with self.assertRaisesRegex(ValueError, "stop-line"):
            self.studio.position()
        self.assertEqual(len(self.studio.conveyor.moves), 0)

    def test_busy_guard_and_immediate_stop(self):
        gate = threading.Event()
        self.studio.submit("testing", lambda: gate.wait(2))
        try:
            with self.assertRaises(StationBusy):
                self.studio.submit("second", lambda: None)
            with self.assertRaises(StationBusy):
                self.studio.set_mode("hardware")
            self.studio.stop()
            self.assertTrue(self.studio.cancel.is_set())
        finally:
            gate.set()

    def test_stop_failure_still_invalidates_plan_and_device(self):
        self.studio.demo()
        self.studio.conveyor = FakeBelt()
        with patch.object(self.studio.conveyor, "stop", side_effect=OSError("USB disconnected")):
            self.studio.stop()
        self.assertIsNone(self.studio.plan)
        self.assertIsNone(self.studio.conveyor)
        self.assertFalse(self.studio.state["conveyor"]["position_known"])

    def test_import_does_not_attach_unrelated_camera_inspection(self):
        payload = json.dumps([profile(0, 0), profile(1, 1)]).encode()
        self.studio.import_scan(payload, "scan.json")
        folder = self.studio.run_folder(self.studio.state["run_id"])
        self.assertFalse((folder / "inspection.json").exists())
        self.assertEqual((folder / "original_import.bin").read_bytes(), payload)
        self.assertEqual(self.studio.analysis["summary"]["provenance"], "imported_unverified")

    def test_configuration_survives_restart_and_invalidates_existing_plan(self):
        self.studio.demo()
        config = copy.deepcopy(self.studio.config)
        config["scan"]["laser_line_s_mm"] = 120
        self.studio.update_config(config)
        self.assertIsNone(self.studio.plan)
        other = Studio(output=self.temporary.name, pipeline_factory=FakePipeline)
        try:
            self.assertEqual(other.config["scan"]["laser_line_s_mm"], 120)
        finally:
            other.close()

    def test_pre_cancelled_serial_move_never_sends_move(self):
        sys.path.insert(0, str(ROOT / "tests"))
        from test_station import FakeSerial
        link = FakeSerial()
        cancel = threading.Event()
        cancel.set()
        with SerialConveyor("fake", serial_factory=lambda *a, **kw: link) as belt:
            with self.assertRaisesRegex(RuntimeError, "cancelled"):
                belt.move(move_spec(1, 2, 10, 40), stop_event=cancel)
        self.assertFalse(any(line.startswith("MOVE ") for line in link.sent))


class StudioHttpTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.studio = Studio(output=self.temporary.name, pipeline_factory=FakePipeline)
        self.server = create_server(self.studio, 0)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.studio.close()
        self.temporary.cleanup()

    def post(self, path, payload, token=None, origin=None):
        headers = {"Content-Type": "application/json", "X-Station-Token": token or self.studio.token}
        if origin:
            headers["Origin"] = origin
        return urlopen(Request(self.url+path, data=json.dumps(payload).encode(), headers=headers), timeout=3)

    def test_page_token_security_and_host_rebinding_guard(self):
        page = urlopen(self.url).read().decode()
        self.assertIn(self.studio.token, page)
        for token, origin in [("wrong", None), (self.studio.token, "https://untrusted.example")]:
            with self.subTest(token=token, origin=origin), self.assertRaises(HTTPError) as caught:
                self.post("/api/mode", {"mode": "hardware"}, token, origin)
            self.assertEqual(caught.exception.code, 403)
        with self.assertRaises(HTTPError) as caught:
            urlopen(Request(self.url+"/api/state", headers={"Host": "untrusted.example"}))
        self.assertEqual(caught.exception.code, 403)

    def test_invalid_and_concurrent_commands_are_rejected(self):
        with self.assertRaises(HTTPError) as caught:
            self.post("/api/conveyor/move", {"distance_mm": -1, "speed_mm_s": 2})
        self.assertEqual(caught.exception.code, 400)
        gate = threading.Event()
        self.studio.submit("testing", lambda: gate.wait(2))
        try:
            with self.assertRaises(HTTPError) as caught:
                self.post("/api/demo", {})
            self.assertEqual(caught.exception.code, 409)
        finally:
            gate.set()

    def test_real_http_bundle_contains_actual_source_and_vision_record(self):
        self.studio.demo()
        self.studio.save_observation()
        run_id = self.studio.state["run_id"]
        response = urlopen(self.url+f"/api/runs/{run_id}/bundle.zip")
        with zipfile.ZipFile(io.BytesIO(response.read())) as archive:
            self.assertTrue({"source.png", "overlay.jpg", "inspection.json", "manifest.json"} <= set(archive.namelist()))
        with self.assertRaises(HTTPError):
            urlopen(self.url+"/api/runs/../../.capture-server-token")

    def test_stop_line_endpoint_uses_exact_held_frame_identity(self):
        self.studio.demo()
        snapshot = self.studio.snapshot()
        version = snapshot["camera"]["frame_version"]
        self.assertIsInstance(version, str)
        payload = {"points_xy_px": [[900, 60], [900, 710]], "image_size_px": [1024, 768],
                   "frame_version": version, "clearance_mm": 2, "tolerance_mm": .5}
        self.post("/api/calibration/stop-line", payload).close()
        self.assertEqual(self.studio.config["positioning"]["stop_line"]["points_xy_px"], payload["points_xy_px"])
        self.assertFalse(self.studio.config["positioning"]["stop_line"]["calibrated"])
        payload["frame_version"] = "old-frame"
        with self.assertRaises(HTTPError) as caught:
            self.post("/api/calibration/stop-line", payload)
        self.assertEqual(caught.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
