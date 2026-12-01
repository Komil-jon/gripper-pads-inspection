"""Local station coordinator. Device ownership and long actions live off HTTP threads."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timezone
import io
import json
import math
import platform
from pathlib import Path
import secrets
import logging
import threading
import time

import cv2
import numpy as np
from PIL import Image

from .acquisition import simulate_scan
from .calibration import same_phone_stream
from .planning import move_spec, plan_scan, positive
from .surface import analyse, import_profiles, normalise_profiles

ROOT = Path(__file__).resolve().parents[2]


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


_CONNECTING = threading.Lock()

class StationBusy(ValueError):
    pass


class Studio:
    def __init__(self, config=None, output=None, pipeline_factory=None, conveyor_factory=None):
        self.lock = threading.RLock()
        self.model_lock = threading.Lock()
        self.camera_lock = threading.Lock()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="station")
        self.cancel = threading.Event()
        self.shutdown = threading.Event()
        self.camera_stop = threading.Event()
        self.camera_thread = None
        self.phone = None
        self.frame = None
        self.jpeg = None
        self.record = None
        self.overlay = None
        self.plan = None
        self.positioned_plan = None
        self.inspection_config = None
        self.analysis = None
        self.pipeline = None
        self.approach_gain = 1.0  # measured/commanded travel on long approaches (learnt per session)
        self.pipeline_factory = pipeline_factory
        self.conveyor_factory = conveyor_factory
        self.conveyor = None
        self.output = Path(output or ROOT / "outputs/studio")
        self.runs = self.output / "runs"
        self.runs.mkdir(parents=True, exist_ok=True)
        saved_config = self.output / "station.local.json"
        self.config = json.loads(Path(config or (saved_config if saved_config.is_file() else ROOT / "configs/station/fixed.example.json")).read_text())
        from .belt_calibration import fit_speed_limits
        fit_speed_limits(self.config["conveyor"], self.config.get("scan"))  # e.g. 10.75 -> 10 mm/s (report limit)
        self.token = secrets.token_hex(24)
        # Phone pairing token, kept in the local output folder so the phone stays paired across
        # restarts; printed at startup. Delete phone_token.txt to issue a new one.
        token_file = self.output / "phone_token.txt"
        saved = token_file.read_text().strip() if token_file.is_file() else ""
        self.phone_token = saved if len(saved) >= 32 else secrets.token_urlsafe(24)
        if self.phone_token != saved:
            token_file.write_text(self.phone_token + "\n")
            token_file.chmod(0o600)
        self.state = {"mode": "simulation", "phase": "idle", "busy": False, "operation": None, "progress": 0,
                      "error": None, "model": {"status": "not_loaded", "name": "active model", "stages": []},
                      "model_versions": [], "model_active": None,
                      "camera": {"connected": False, "index": 0, "live_detection": False, "source": "dataset_preview", "fps": 0},
                      "conveyor": {"connected": False, "port": None, "position_mm": 0, "position_known": True,
                                   "position_source": "simulation", "last_move": None},
                      "scanner": {"connected": False, "backend": "unavailable", "model": "scanCONTROL 2700/100"},
                      "inspection": None, "plan": None, "plan_error": None, "analysis": None, "run_id": None,
                      "positioning": {"status": "not_positioned", "gap_mm": None, "corrections": 0},
                      "events": [], "started_at": now()}
        self.refresh_model_versions()
        self.event("Station ready", "Choose a dataset frame or connect your camera.")

    def refresh_model_versions(self):
        try:
            versions, active = self.model_versions(), self.active_version()
        except OSError:
            versions, active = [], None
        with self.lock:
            self.state["model_versions"], self.state["model_active"] = versions, active

    def event(self, title, detail="", kind="info"):
        with self.lock:
            self.state["events"].append({"time": now(), "title": title, "detail": detail, "kind": kind})
            self.state["events"] = self.state["events"][-60:]

    def snapshot(self):
        # Background threads (phone frames, moves) can change nested state while it is
        # copied; retry instead of failing the request.
        for attempt in range(5):
            try:
                return self._snapshot()
            except RuntimeError:
                if attempt == 4:
                    raise
                time.sleep(.01)

    def _snapshot(self):
        with self.lock:
            if self.phone:
                with self.phone.lock:
                    latest = self.phone.latest
                self.state['camera']['connected'] = bool(latest and not self.camera_stop.is_set() and time.monotonic()-latest[2] <= 4)
            state = deepcopy({k: v for k, v in self.state.items() if k != "analysis"})
            state["analysis"] = {"summary": deepcopy(self.analysis["summary"])} if self.analysis else None
            return {**state, "config": deepcopy(self.config), "runs": self.list_runs()}

    def submit(self, name, function):
        with self.lock:
            if self.state["busy"]:
                raise StationBusy("Finish or stop the current operation first")
            self.cancel.clear()
            self.state.update(busy=True, operation=name, phase=name, error=None, progress=0)
        def work():
            try:
                if self.cancel.is_set():
                    raise RuntimeError("Operation stopped before it started")
                function()
                with self.lock:
                    if self.cancel.is_set():
                        self.state.update(phase="stopped", error=None)
                    elif self.state["phase"] == name:
                        self.state["phase"] = "idle"
            except Exception as error:
                logging.getLogger("gripper_studio").warning("Operation %s ended: %s", name, error,
                                                            exc_info=not isinstance(error, (ValueError, RuntimeError)))
                with self.lock:
                    self.state.update(phase="stopped" if self.cancel.is_set() else "error",
                                      error=None if self.cancel.is_set() else str(error))
                self.event("Stopped" if self.cancel.is_set() else "Action needs attention", str(error), "warning")
            finally:
                with self.lock:
                    self.state.update(busy=False, operation=None)
        self.executor.submit(work)

    def stop(self):
        self.cancel.set()
        self.camera_stop.set()  # stop new camera inference while the operator investigates
        with self.lock:
            self.state["camera"]["live_detection"] = False
            belt = self.conveyor
            if not self.state["busy"]:
                self.state["phase"] = "stopped"
        if belt is not None:
            try:
                belt.stop()
            except Exception as error:
                self.event("Serial stop unconfirmed", str(error) + "; position is unknown.", "warning")
                belt.close()
                with self.lock:
                    self.conveyor = None
                    self.state["conveyor"].update(connected=False, port=None)
            with self.lock:
                self.state["conveyor"].update(position_known=False, position_mm=None)
        self.invalidate_plan()
        self.event("Stop requested", "Motion pulses stop; motor power is unchanged.", "warning")

    def invalidate_plan(self):
        with self.lock:
            self.plan = None
            self.positioned_plan = None
            self.state["positioning"] = {"status": "not_positioned", "gap_mm": None, "corrections": 0}
            self.state["plan"] = None
            self.state["plan_error"] = "Capture a stationary frame to calculate a new position."

    @staticmethod
    def model_versions(weights=None):
        """Installed CV versions: folders in weights/ with a detector, U-Net and installed_models.json."""
        weights = Path(weights) if weights else ROOT / "weights"
        out = []
        for folder in sorted(p for p in weights.iterdir() if p.is_dir()):
            manifest = folder / "installed_models.json"
            if not ((folder / "detector.pt").is_file() and (folder / "unet.pt").is_file() and manifest.is_file()):
                continue
            try:
                info = json.loads(manifest.read_text())
            except ValueError:
                continue
            threshold = (info.get("damage_operating_threshold") or {}).get("value")
            out.append({"name": folder.name, "run_id": info.get("run_id"), "description": info.get("description", ""),
                        "confidence": info.get("recommended_demo_confidence"),
                        "damage": (folder / "damage.pt").is_file(), "damage_threshold": threshold})
        return out

    def active_version(self):
        from gripper_cv.pipeline import active_model_dir
        return active_model_dir(ROOT / "weights").name

    def select_model(self, name):
        """Switch the CV version used for every following inspection (weights/active.json)."""
        names = [v["name"] for v in self.model_versions()]
        if name not in names:
            raise ValueError(f"Unknown model version {name!r}; installed: {', '.join(names)}")
        with self.lock:
            if self.state["busy"]:
                raise StationBusy("Finish the current operation before changing the model")
        with self.model_lock:  # never swap models in the middle of an inspection
            write_json(ROOT / "weights/active.json", {"model_dir": name})
            self.pipeline = None
            with self.lock:
                self.state["model"] = {"status": "not_loaded", "name": name, "version": name, "stages": []}
                self.invalidate_plan()
        self.refresh_model_versions()
        self.event("Model version changed", f"{name}; loads on the next inspection. Capture the pad again.")

    def get_pipeline(self):
        if self.pipeline is None:
            with self.lock:
                self.state["model"]["status"] = "loading"
            if self.pipeline_factory:
                self.pipeline = self.pipeline_factory()
            else:
                from gripper_cv.pipeline import InspectionPipeline
                self.pipeline = InspectionPipeline.from_args(use_damage=True)
            c = self.pipeline.choice
            with self.lock:
                self.state["model"] = {"status": "ready", "name": c.folder.name, "version": c.folder.name,
                                       "run_id": getattr(c, "run_id", None), "confidence": self.pipeline.conf,
                                       "stages": ["Detection", "Contact surface"] + (["Surface anomaly"] if self.pipeline.damage else [])}
            self.event("Vision models ready", f"{c.folder.name} · existing trained detector and segmenter")
        return self.pipeline

    def inspect(self, image, source="photo", demo_geometry=False):
        with self.model_lock:
            pipeline = self.get_pipeline()
            record, overlay = pipeline.inspect(image, {"source": source})
        if self.phone:
            record['camera_stream'] = {'kind': 'phone', 'camera_id': self.state['camera'].get('camera_id'),
                'freshness': 'one-use host challenge followed by a new phone video-frame callback',
                'issued_monotonic': getattr(self, 'camera_frame_captured_at', None)}
        if self.cancel.is_set():
            return
        config = deepcopy(self.config)
        if demo_geometry:
            w, h = image.size
            config["camera"].update(calibrated=False, calibration_id="demo-unmeasured", image_size_px=[w, h],
                                    valid_roi_xyxy_px=[2, 2, w-2, h-2],
                                    homography_px_to_st_mm=[[.1, 0, -w*.05], [0, .1, -h*.05], [0, 0, 1]])
            config["scan"]["usable_t_range_mm"] = [-50, 50]
            config["conveyor"]["calibrated"] = False
            from .calibration import mapping_fingerprint
            stop = config.get("positioning", {}).get("stop_line")
            if stop and stop.get("camera_mapping_sha256") != mapping_fingerprint(config["camera"]):
                config["positioning"]["stop_line"] = None
        plan, error = None, None
        try:
            plan = plan_scan(record, config)
        except (ValueError, KeyError) as problem:
            error = str(problem)
        _, encoded = cv2.imencode(".jpg", overlay, [cv2.IMWRITE_JPEG_QUALITY, 87])
        with self.lock:
            self.record, self.overlay, self.plan = record, overlay, plan
            self.positioned_plan = None
            self.state["positioning"] = {"status": "not_positioned", "gap_mm": None, "corrections": 0}
            self.inspection_config = config
            self.inspected_at = time.monotonic()
            self.frame = image.copy()
            self.jpeg = encoded.tobytes()
            objects = [{k: o.get(k) for k in ("instance_id", "detection_score", "detection_bbox_xyxy_px", "surface_damage")}
                       for o in record["objects"]]
            self.state["inspection"] = {"id": record["inspection_id"], "created_at": now(), "source": source,
                                        "image_size_px": list(image.size), "objects": objects, "summary": record["summary"],
                                        "inference_seconds": record.get("inference_seconds"), "demo_geometry": demo_geometry}
            self.state["plan"] = plan
            self.state["plan_error"] = error
            self.state["camera"]["source"] = source
            self.state["camera"]["frame_version"] = str(time.time_ns())
        if source != "camera_live":
            self.event("Frame inspected", f"{len(objects)} pad(s) · {record['summary']['verdict'].replace('_', ' ')}")

    def demo(self):
        with self.lock:
            if self.state["mode"] != "simulation":
                raise ValueError("Dataset demo is available in simulation mode")
            if self.state["camera"]["connected"]:
                raise ValueError("Disconnect the camera before loading a dataset frame")
        with Image.open(ROOT / "examples/syn_0001/rgb.jpg") as photo:
            self.inspect(photo.convert("RGB"), "dataset", demo_geometry=True)

    def start_camera(self, index=0, live=True):
        if self.phone:
            raise ValueError('Disconnect the phone camera first')
        if type(index) is not int or not 0 <= index <= 12:
            raise ValueError("Camera index must be 0–12")
        if self.camera_thread and self.camera_thread.is_alive():
            raise ValueError("Disconnect the current camera first")
        self.invalidate_plan()
        with self.camera_lock:
            self.camera_frame, self.camera_frame_captured_at = None, 0
        with self.lock:
            self.frame = self.jpeg = self.record = self.overlay = None
            self.state['inspection'] = None
        self.camera_stop.clear()
        def capture():
            backend = cv2.CAP_AVFOUNDATION if platform.system() == "Darwin" else cv2.CAP_ANY
            cap = cv2.VideoCapture(index, backend)
            try:
                if not cap.isOpened():
                    raise ValueError("Camera unavailable. Check camera permission and its index.")
                w, h = self.config["camera"]["image_size_px"]
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
                with self.lock:
                    self.state["camera"].update(connected=True, index=index, live_detection=live, source="camera", input_kind='usb', pairing=None)
                self.event("Camera connected", f"Camera {index}; coordinates refer to the full source frame.")
                last_detection, last_preview = 0, 0
                while not self.camera_stop.is_set() and not self.shutdown.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        raise ValueError("Camera stopped returning frames")
                    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    with self.camera_lock:
                        self.camera_frame = image
                        self.camera_frame_captured_at = time.monotonic()
                    current = time.monotonic()
                    with self.lock:
                        detect = self.state["camera"]["live_detection"] and not self.state["busy"]
                    if detect and current - last_detection > .75:
                        # Model use is serialised with photo/capture actions.
                        self.inspect(image, "camera_live")
                        last_detection = current
                    elif not detect and current - last_preview > .2 and self.state["camera"]["source"] != "camera_capture":
                        _, encoded = cv2.imencode(".jpg", frame)
                        with self.lock:
                            self.jpeg = encoded.tobytes()
                            self.state["camera"]["frame_version"] = str(time.time_ns())
                        last_preview = current
                    self.camera_stop.wait(.03)
            except Exception as error:
                self.event("Camera needs attention", str(error), "warning")
                with self.lock:
                    self.state["error"] = str(error)
            finally:
                cap.release()
                with self.lock:
                    self.state["camera"]["connected"] = False
                    if self.state["camera"]["source"] in ("camera", "camera_live"):
                        self.state["camera"]["source"] = "camera_disconnected"
        self.camera_thread = threading.Thread(target=capture, daemon=True, name="station-camera")
        self.camera_thread.start()

    def start_phone(self, port=8772, live=True):
        if self.phone or (self.camera_thread and self.camera_thread.is_alive()):
            raise ValueError('Disconnect the current camera first')
        if type(port) is not int or not 0 <= port <= 65535:
            raise ValueError('Invalid phone camera port')
        from .phone import PhoneCamera
        self.camera_stop.clear()
        self.invalidate_plan()
        with self.camera_lock:
            self.camera_frame, self.camera_frame_captured_at = None, 0
        with self.lock:
            self.frame = self.jpeg = self.record = self.overlay = None
            self.state['inspection'] = None
        self.phone = PhoneCamera(self, port, self.phone_token)
        from .phone import lan_addresses, setup_text
        addresses = lan_addresses()
        with self.lock:
            self.state['camera'].update(connected=False, input_kind='phone', source='phone_waiting',
                live_detection=live, pairing={'port': self.phone.server.server_port, 'token': self.phone.token,
                                              'addresses': addresses})
        print(setup_text(self.phone.server.server_port, self.phone.token, addresses), flush=True)
        def consume():
            last = None
            while not self.camera_stop.is_set() and not self.shutdown.is_set():
                receiver = self.phone
                if receiver is None: break
                with receiver.lock:
                    latest = receiver.latest
                    camera_id = receiver.identity
                if latest and latest[1] != last:
                    image, issued, received = latest
                    last = issued
                    with self.camera_lock:
                        self.camera_frame, self.camera_frame_captured_at = image, issued
                    self.phone_received_at = received
                    with self.lock:
                        self.state['camera'].update(connected=True, camera_id=camera_id,
                            image_size_px=list(image.size), frame_age_s=time.monotonic()-issued)
                        detect = self.state['camera']['live_detection'] and not self.state['busy']
                        held = self.state['camera']['source'] == 'camera_capture'
                    if detect:
                        try: self.inspect(image, 'camera_live')
                        except Exception as error: self.event('Phone vision needs attention', str(error), 'warning')
                    elif not held:
                        out = io.BytesIO(); image.save(out, format='JPEG')
                        with self.lock:
                            self.jpeg = out.getvalue()
                            self.state['camera'].update(source='phone_preview', frame_version=str(time.time_ns()))
                self.camera_stop.wait(.04)
        self.camera_thread = threading.Thread(target=consume, daemon=True, name='station-phone')
        self.camera_thread.start()
        self.event('Phone receiver ready', 'Pair the app using the camera-only port and token; keep the phone fixed.')

    def capture(self):
        with self.camera_lock:
            image = getattr(self, "camera_frame", None)
            if image is None or not self.state["camera"]["connected"]:
                raise ValueError("Connect a camera before capturing")
            image = image.copy()
            if self.phone and time.monotonic() - getattr(self, 'camera_frame_captured_at', 0) > 3:
                raise ValueError('Phone frame is stale; reconnect the stream')
        with self.lock:
            self.state["camera"]["live_detection"] = False
        self.inspect(image, "camera_capture")

    def disconnect_camera(self):
        self.camera_stop.set()
        self.invalidate_plan()
        if self.phone:
            self.phone.close()
            self.phone = None
        if self.camera_thread:
            self.camera_thread.join(timeout=4)
            if self.camera_thread.is_alive():
                raise ValueError("Camera is still closing; wait before reconnecting")
        self.event("Camera disconnected", "The last inspected frame remains available.")
        with self.lock:
            self.state['camera'].update(connected=False, pairing=None)

    def set_mode(self, mode):
        if mode not in ("simulation", "hardware"):
            raise ValueError("Choose simulation or hardware")
        with self.lock:
            if self.state["busy"]:
                raise StationBusy("Stop the current operation before changing mode")
            if self.conveyor:
                self.conveyor.stop()
                self.conveyor.close()
                self.conveyor = None
            self.state["mode"] = mode
            self.state["conveyor"].update(connected=False, port=None, position_mm=0 if mode == "simulation" else None,
                                            position_known=mode == "simulation", position_source="simulation" if mode == "simulation" else "unavailable")
            self.state["phase"] = "idle"
            self.invalidate_plan()
        self.event("Mode changed", "Simulation sends no hardware commands." if mode == "simulation" else "Connect the Arduino and load measured calibration for motion.")

    def update_config(self, config, from_operation=False):
        """Validate and save a configuration. ``from_operation`` is for the running
        operation's own result (e.g. a calibration), which may save while busy."""
        # Exercise numeric/geometry validation before saving a supplied mapping.
        if not isinstance(config, dict):
            raise ValueError("Supply a station configuration object")
        camera, belt, scan = config["camera"], config["conveyor"], config["scan"]
        from .calibration import project
        size = camera["image_size_px"]
        if len(size) != 2 or any(type(n) is not int or n < 16 or n > 8000 for n in size):
            raise ValueError("Invalid camera image dimensions")
        project([[0, 0], size], camera["homography_px_to_st_mm"])
        for key in ("pulses_per_mm", "acceleration_mm_s2", "position_speed_mm_s", "max_cycle_travel_mm"):
            positive(belt[key], key)
        for key in ("speed_mm_s", "profile_rate_hz", "edge_margin_mm"):
            positive(scan[key], key)
        positioning = config.get("positioning", {})
        pad_height = positioning.get("pad_height_mm", 0) or 0
        mount_height = camera.get("mount_height_mm")
        if not isinstance(pad_height, (int, float)) or not 0 <= pad_height <= 100:
            raise ValueError("Pad thickness must be 0-100 mm (0 turns the height correction off)")
        if mount_height is not None and (not isinstance(mount_height, (int, float)) or not 50 <= mount_height <= 2000):
            raise ValueError("Camera height must be 50-2000 mm, measured from the lens to the belt")
        if pad_height > 0 and mount_height is None:
            raise ValueError("Enter the camera height (lens to belt) to use the pad thickness correction")
        for key, default in (("verify_window_mm", 5), ("fine_speed_mm_s", 2)):
            positive(positioning.get(key, default), key)
        if not 1 <= positioning.get("max_corrections", 8) <= 20 or not 0 <= positioning.get("settle_time_s", .15) <= 1:
            raise ValueError("Positioning needs 1–20 corrections and 0–1 seconds settling time")
        stop = positioning.get("stop_line")
        if stop:
            from .calibration import mapping_fingerprint, stop_line_from_marks
            if stop.get("camera_mapping_sha256") != mapping_fingerprint(camera):
                raise ValueError("Stop-line mapping changed; select the two marks again")
            checked = stop_line_from_marks(stop["points_xy_px"], camera, stop["clearance_mm"], stop["tolerance_mm"])
            if abs(checked["s_mm"] - stop["s_mm"]) > 1e-6 or checked["t_range_mm"] != stop["t_range_mm"]:
                raise ValueError("Stop-line coordinates do not match the selected marks")
        with self.lock:
            if self.state["busy"] and not from_operation:
                raise StationBusy("Configuration cannot change during an operation")
            self.config = deepcopy(config)
            write_json(self.output / "station.local.json", self.config)
            self.invalidate_plan()
        self.event("Station configuration saved", "Recapture the pad before positioning.")

    def define_stop_line(self, marks, image_size, frame_version, clearance=2, tolerance=.5):
        from .calibration import stop_line_from_marks
        with self.lock:
            if self.state["busy"]:
                raise StationBusy("Finish the current operation before marking the stop line")
            if self.frame is None or self.inspection_config is None:
                raise ValueError("Capture a camera frame before selecting the stop-line marks")
            if list(self.frame.size) != image_size or self.state["camera"].get("frame_version") != frame_version:
                raise ValueError("The camera frame changed; capture and mark it again")
            if self.state["camera"]["connected"] and self.state["camera"]["source"] != "camera_capture":
                raise ValueError("Capture and hold the camera frame before selecting marks")
            # Save into the CURRENT settings (belt scale, direction, heights may have been
            # updated since the frame was held); the held frame only supplies the marks.
            from .calibration import mapping_fingerprint
            config = deepcopy(self.config)
            if mapping_fingerprint(self.inspection_config["camera"]) != mapping_fingerprint(config["camera"]):
                if config["camera"].get("calibrated") is True:
                    raise ValueError("The camera mapping changed after this frame was held (or this is a sample image); "
                                     "capture & hold a camera frame again, then mark the line")
                config["camera"] = deepcopy(self.inspection_config["camera"])  # simulation: the sample's own mapping
            stop = stop_line_from_marks(marks, config["camera"], clearance, tolerance)
            stop["calibrated"] = (stop["calibrated"] and self.state["camera"]["connected"] and
                                   self.state["inspection"]["source"] == "camera_capture")
            config.setdefault("positioning", {})["stop_line"] = stop
            if not config["scan"].get("usable_t_range_measured"):
                # Until the laser line width is measured, the usable width is the belt
                # between the two stop-line marks (same camera coordinates).
                config["scan"]["usable_t_range_mm"] = list(stop["t_range_mm"])
                config["scan"]["usable_t_range_source"] = "belt width between the stop-line marks; laser line width not yet measured"
            self.update_config(config)
            self.inspection_config = deepcopy(config)
            try:
                self.plan = plan_scan(self.record, config)
                self.state["plan"] = self.plan
                self.state["plan_error"] = None
            except ValueError as error:
                self.state["plan_error"] = str(error)
        self.event("Stop line saved", "Two side marks registered to the current camera plane; no motor movement.")
        return stop

    def connect_conveyor(self, port):
        if self.state["mode"] != "hardware":
            raise ValueError("Choose hardware mode to connect an Arduino")
        if self.conveyor:
            raise ValueError("Arduino is already connected")
        from .conveyor import SerialConveyor
        # Only ports discovered on this computer may be opened from the UI.
        if port not in [p["device"] for p in self.ports()]:
            raise ValueError("Select an available serial port")
        # One connection attempt at a time: a double click must not open the port twice.
        if not _CONNECTING.acquire(blocking=False):
            raise ValueError("Already connecting to the Arduino; wait a few seconds")
        try:
            if self.conveyor:
                raise ValueError("Arduino is already connected")
            self.conveyor = (self.conveyor_factory or SerialConveyor)(port)
        finally:
            _CONNECTING.release()
        with self.lock:
            self.state["conveyor"].update(connected=True, port=port, position_known=False, position_mm=None,
                                          can_reverse=bool(getattr(self.conveyor, "can_reverse", False)))
        self.event("Arduino connected", "Bounded-move firmware handshake verified; absolute belt position is unknown.")

    @staticmethod
    def ports():
        try:
            from serial.tools import list_ports
            return [{"device": p.device, "description": p.description} for p in list_ports.comports()]
        except ImportError:
            return []

    def make_move(self, distance, speed, max_distance=None, acceleration=None):
        belt = self.config["conveyor"]
        ppm = belt["pulses_per_mm"]
        limit = float(belt["position_speed_mm_s"])
        # The firmware runs a whole number of pulses per second; rounding the rate to the
        # nearest pulse could land a hair above the limit (10.75 mm/s x 147.16 = 1581.97 -> 1582
        # pulses/s = 10.7502 mm/s). Requests at or above the limit use the fastest whole rate within it.
        if speed >= limit:
            speed = math.floor(limit * ppm) / ppm
        spec = move_spec(distance, speed, acceleration or belt["acceleration_mm_s2"], ppm)
        max_distance = float(max_distance if max_distance is not None else belt["max_cycle_travel_mm"])
        if spec["distance_mm"] > max_distance:
            raise ValueError(f"Move of {spec['distance_mm']:.1f} mm exceeds the travel limit of {max_distance:.0f} mm")
        if spec["speed_mm_s"] > limit + 1e-9:
            raise ValueError(f"Move speed {spec['speed_mm_s']:.2f} mm/s exceeds the limit of {limit:.2f} mm/s")
        return spec

    def move(self, spec):
        hardware = self.state["mode"] == "hardware"
        if hardware and (self.conveyor is None or self.config["conveyor"].get("calibrated") is not True):
            raise ValueError("Connect the Arduino and load measured belt calibration before moving")
        self.invalidate_plan()
        with self.lock:
            self.state["conveyor"]["last_move"] = spec
            self.state["camera"]["live_detection"] = False
        self.event("Conveyor move started", f"{spec['distance_mm']:.2f} mm" + (" in reverse" if spec.get("direction") == "reverse" else "") +
                   f" at {spec['speed_mm_s']:.2f} mm/s" + (" · simulated" if not hardware else ""))
        if hardware:
            try:
                receipt = self.conveyor.move(spec, stop_event=self.cancel, on_progress=self._progress)
                with self.lock:
                    self.state["conveyor"]["last_receipt"] = receipt
            except Exception:
                self.conveyor.close()
                self.conveyor = None
                with self.lock:
                    self.state["conveyor"].update(position_mm=None, position_known=False, connected=False, port=None)
                raise
        else:
            self.animate_move(spec, "moving")
        with self.lock:
            belt = self.state["conveyor"]
            if belt["position_known"] and not self.cancel.is_set():
                belt["position_mm"] += -spec["distance_mm"] if spec.get("direction") == "reverse" else spec["distance_mm"]
            self.state["progress"] = 1 if not self.cancel.is_set() else self.state["progress"]
        self.event("Move stopped" if self.cancel.is_set() else "Move complete",
                   f"{receipt['pulses_emitted']} pulses emitted; belt displacement remains unmeasured." if hardware else "Simulated travel only.")

    def _progress(self, fraction):
        with self.lock:
            self.state["progress"] = fraction

    def animate_move(self, spec, phase):
        duration = max(.8, min(8, spec["ideal_duration_s"] / 4))
        started = time.monotonic()
        with self.lock:
            self.state.update(phase=phase, progress=0)
        while not self.cancel.is_set():
            fraction = min(1, (time.monotonic() - started) / duration)
            self._progress(fraction)
            if fraction >= 1:
                return
            self.cancel.wait(.05)

    def position(self):
        with self.lock:
            plan = deepcopy(self.plan)
            record = deepcopy(self.record)
        if not plan or not record:
            raise ValueError("Inspect one stationary pad and calculate a plan first")
        if self.state["mode"] == "hardware":
            if self.phone and not same_phone_stream(self.config['camera'].get('input_source'), self.state['camera'].get('camera_id')):
                raise ValueError('The phone stream resolution differs from the calibrated one; recalibrate the camera')
            if not self.phone and str(self.config['camera'].get('input_source', '')).startswith('phone:'):
                raise ValueError('This mapping belongs to the phone. Recalibrate the USB camera')
            if plan["simulation_only"] or not record.get("image") or self.state["inspection"]["source"] != "camera_capture" or time.monotonic() - self.inspected_at > 30:
                raise ValueError("Hardware positioning requires a fresh stationary camera capture and measured camera/belt calibration")
            if not plan["positioning"]["line_calibrated"] or not self.state["camera"]["connected"]:
                raise ValueError("Calibrate the two stop-line marks and connect the camera before positioning")
            self._position_with_camera(plan)
        else:
            if plan["position_move"]["pulses"]:
                self.move(plan["position_move"])
            if not self.cancel.is_set():
                self.positioned_plan = plan
                self.state["positioning"] = {"status": "at_line", "gap_mm": 0, "corrections": 0, "simulated": True}
                self.state["phase"] = "at_line"

    def _capture_for_position(self, after):
        while not self.cancel.is_set() and time.monotonic() - after < 3:
            with self.camera_lock:
                if self.state["camera"]["connected"] and getattr(self, "camera_frame_captured_at", 0) > after:
                    return self.camera_frame.copy()
            self.cancel.wait(.03)
        raise ValueError("No fresh camera frame after movement; positioning stopped")

    def _camera_point_s(self):
        """Belt position (s, mm) directly under the lens: the foot point from the camera
        pose when the camera height is known, otherwise the image centre on the belt."""
        from .calibration import camera_pose, project
        camera = self.config["camera"]
        if camera.get("mount_height_mm"):
            return float(camera_pose(camera, camera["mount_height_mm"])["foot_st_mm"][0]), "lens foot point (camera pose)"
        w, h = camera["image_size_px"]
        return float(project([[(w - 1) / 2, (h - 1) / 2]], camera["homography_px_to_st_mm"])[0][0]), "image centre"

    def _look_then_move(self, plan):
        """Report method: photo 1 finds the pad; the belt brings its leading edge directly
        under the lens; photo 2 there measures the gap to the target (least parallax and
        lens distortion, pad nearest the camera); one final move with gentle ramps takes it
        to the target. A photo after the final move is recorded as a check only: it is
        taken further from the lens, so it never drives a move."""
        options = self.config.get("positioning", {})
        belt = self.config["conveyor"]
        speed = belt["position_speed_mm_s"]
        gentle = positive(options.get("final_acceleration_mm_s2", 4), "final acceleration")
        steps, photos, started = [], [], time.monotonic()

        def photo(label):
            self.cancel.wait(options.get("settle_time_s", .15))
            self.inspect(self._capture_for_position(time.monotonic()), "camera_capture")
            current = self.plan
            entry = {"photo": label, "plan_error": None if current else self.state["plan_error"]}
            if current:
                entry.update(leading_s_mm=current["positioning"]["leading_s_mm"],
                             gap_to_target_mm=current["positioning"]["gap_to_target_mm"],
                             parallax_corrected_mm=current["geometry"].get("parallax_corrected_mm"))
            photos.append(entry)
            return current

        def publish(status, **extra):
            with self.lock:
                self.state["positioning"] = {"status": status, "method": "look_then_move", "steps": steps, "photos": photos,
                                             "simulated": False, "elapsed_s": time.monotonic() - started,
                                             "moves": len(steps), "corrections": 0, **extra}

        def run(spec, kind, gap_before):
            moved_at = time.monotonic()
            self.move(spec)
            entry = {"step": len(steps) + 1, "kind": kind, "gap_before_mm": gap_before,
                     "commanded_mm": -spec["distance_mm"] if spec.get("direction") == "reverse" else spec["distance_mm"],
                     "pulses": spec["pulses"], "speed_mm_s": spec["speed_mm_s"],
                     "acceleration_mm_s2": spec["acceleration_mm_s2"], "move_s": time.monotonic() - moved_at}
            steps.append(entry)
            return entry

        try:
            first = photo("photo_1")
            if not first:
                raise ValueError(self.state["plan_error"] or "Pad could not be measured in the first photo")
            gap1 = first["positioning"]["gap_to_target_mm"]
            budget = max(float(belt["max_cycle_travel_mm"]), abs(gap1) * 1.1 + 30)
            camera_s, camera_source = self._camera_point_s()
            publish("centring", initial_gap_mm=gap1, camera_point_s_mm=camera_s, camera_point_source=camera_source)
            # 1) Leading edge under the lens - but never closer than the stop-short margin to
            #    the target, in case the target lies before the camera point.
            lead1 = first["geometry"]["s_max_mm"]
            centre = min(camera_s - lead1, gap1 - max(5.0, .04 * gap1))
            if centre >= 2:
                step = run(self.make_move(centre, speed, budget, gentle), "centre", gap1)
                if self.cancel.is_set():
                    return
            second = photo("photo_2")
            if not second:
                raise ValueError(self.state["plan_error"] or "Pad could not be measured under the camera")
            gap2 = second["positioning"]["gap_to_target_mm"]
            if steps:
                progress = second["positioning"]["leading_s_mm"] - first["positioning"]["leading_s_mm"]
                steps[-1].update(measured_progress_mm=progress, progress_error_mm=progress - steps[-1]["commanded_mm"],
                                 gap_after_mm=gap2)
                if steps[-1]["commanded_mm"] > 50 and progress > 0:
                    ratio = min(1.05, max(.95, progress / steps[-1]["commanded_mm"]))
                    self.approach_gain = .5 * self.approach_gain + .5 * ratio
                if progress < min(steps[-1]["commanded_mm"] * .2, .2):
                    raise ValueError("Camera did not confirm the centring move; check slip, direction and detection")
            tolerance = second["positioning"]["tolerance_mm"]
            publish("final_move", initial_gap_mm=gap1, measured_gap_mm=gap2, camera_point_s_mm=camera_s,
                    camera_point_source=camera_source)
            # 2) One final move from the photo-2 measurement (gentle ramps, learnt travel ratio).
            if gap2 < -tolerance:
                if not getattr(self.conveyor, "can_reverse", self.state["mode"] != "hardware"):
                    raise ValueError(f"Pad is {-gap2:.1f} mm past the target and this firmware cannot reverse")
                back = -gap2 + float(options.get("reverse_extra_mm", 3))
                run({**self.make_move(back, speed, budget, gentle), "direction": "reverse"}, "reverse", gap2)
                run(self.make_move(back + gap2, speed, budget, gentle), "final", back + gap2)
            elif gap2 > tolerance:
                # The final move covers exactly what photo 2 measured. The travel ratio learnt
                # on the centring move compares photo 1 (image edge: distortion, parallax) with
                # photo 2, so it measures the camera's edge error rather than the belt; on
                # 1 Dec applying it shortened every final move by 2.2 mm on average (ruler gaps
                # 4.6 mm instead of 2 mm, r = 0.82). Opt back in with use_learned_ratio.
                ratio = self.approach_gain if options.get("use_learned_ratio") and gap2 > 50 else 1.0
                run(self.make_move(gap2 / ratio, speed, budget, gentle), "final", gap2)
            if self.cancel.is_set():
                return
            # 3) Check photo: recorded, never used to move.
            check = photo("check_after_final")
            error = (check["positioning"]["leading_s_mm"] - check["positioning"]["target_leading_s_mm"]) if check else None
            positioned = None
            try:
                positioned = plan_scan(self.record, self.config, positioned=True) if check else None
            except ValueError:
                positioned = None
            with self.lock:
                self.positioned_plan = positioned
                self.plan = None
                self.state.update(plan=None, phase="at_line")
            publish("at_line", initial_gap_mm=gap1, measured_gap_mm=gap2, camera_point_s_mm=camera_s,
                    camera_point_source=camera_source, camera_stop_error_mm=error,
                    check_photo_note="camera check after the final move, not used for control",
                    final_gap_mm=gap2, total_s=time.monotonic() - started,
                    travel_commanded_mm=sum(abs(st["commanded_mm"]) for st in steps),
                    move_time_s=sum(st["move_s"] for st in steps))
            self.event("Pad positioned", f"Look-then-move: measured under the camera ({gap2:.2f} mm to go), "
                       f"one final move; check photo {'%+.2f mm' % error if error is not None else 'not measurable'}.", "success")
        except Exception as error:
            self.invalidate_plan()
            publish("verification_failed", error=str(error))
            raise

    def _position_with_camera(self, plan):
        options = self.config.get("positioning", {})
        if options.get("method", "look_then_move") == "look_then_move":
            return self._look_then_move(plan)
        window = positive(options.get("verify_window_mm", 5), "verify window")
        fine_speed = min(positive(options.get("fine_speed_mm_s", 2), "fine speed"), self.config["conveyor"]["position_speed_mm_s"])
        travelled = 0
        # Every move is logged (kept in the trial record): gap before it, commanded
        # distance, pulses, speed, move time and the movement the camera then measured.
        steps, started = [], time.monotonic()
        try:
            image = self._capture_for_position(time.monotonic())
            self.inspect(image, "camera_capture")
            plan = self.plan
            if not plan:
                raise ValueError(self.state["plan_error"] or "Current pad position could not be verified")
            # Travel budget for this pad: what the first photo measured plus room for the
            # stop-short margin, corrections and one back-off - not a fixed number, so a pad
            # anywhere in the view can be positioned, while a runaway is still stopped.
            budget = max(float(self.config["conveyor"]["max_cycle_travel_mm"]),
                         abs(plan["positioning"]["gap_to_target_mm"]) * 1.1 + 30)
            for iteration in range(int(options.get("max_corrections", 8)) + 1):
                if self.cancel.is_set():
                    return
                gap = plan["positioning"]["gap_to_target_mm"]
                with self.lock:
                    self.state["positioning"] = {"status": "verifying", "gap_mm": gap, "corrections": max(0, iteration - 1),
                                                 "moves": iteration, "steps": steps, "simulated": False,
                                                 "initial_gap_mm": steps[0]["gap_before_mm"] if steps else gap,
                                                 "elapsed_s": time.monotonic() - started}
                if -plan["positioning"]["tolerance_mm"] <= gap <= plan["positioning"]["tolerance_mm"]:
                    positioned = plan_scan(self.record, self.config, positioned=True)
                    with self.lock:
                        self.positioned_plan = positioned
                        self.plan = None
                        self.state.update(plan=None, phase="at_line")
                        self.state["positioning"]["status"] = "at_line"
                        # Signed camera estimate (+ beyond target), unclamped; independent checks stay separate.
                        self.state["positioning"]["camera_stop_error_mm"] = (
                            positioned["positioning"]["leading_s_mm"] - positioned["positioning"]["target_leading_s_mm"])
                        self.state["positioning"].update(
                            final_gap_mm=gap, total_s=time.monotonic() - started,
                            travel_commanded_mm=sum(st["commanded_mm"] for st in steps),
                            travel_measured_mm=sum(st["measured_progress_mm"] for st in steps),
                            move_time_s=sum(st["move_s"] for st in steps))
                    self.event("Pad positioned", "Camera checked the leading edge before the stop line.", "success")
                    return
                if iteration == int(options.get("max_corrections", 8)):
                    break
                if gap < -plan["positioning"]["tolerance_mm"]:
                    # Past the target: back off beyond it, then the next moves come forward
                    # again, so every stop ends on a forward move (belt slack taken up).
                    if not getattr(self.conveyor, "can_reverse", self.state["mode"] != "hardware"):
                        raise ValueError(f"Pad is {-gap:.1f} mm past the target and this firmware cannot reverse; "
                                         "upload firmware/conveyor/conveyor.ino")
                    back = -gap + float(options.get("reverse_extra_mm", 3))
                    spec = {**self.make_move(back, fine_speed * 2 if back > 4 else fine_speed, budget), "direction": "reverse"}
                    travelled += spec["distance_mm"]
                    if travelled > budget:
                        raise ValueError(f"Camera-guided approach exceeds this pad's travel budget ({travelled:.0f} of {budget:.0f} mm)")
                    before_s = plan["positioning"]["leading_s_mm"]
                    moved_at = time.monotonic()
                    self.move(spec)
                    move_s = time.monotonic() - moved_at
                    if self.cancel.is_set():
                        return
                    step = {"step": iteration + 1, "kind": "reverse", "gap_before_mm": gap,
                            "commanded_mm": -spec["distance_mm"], "pulses": -spec["pulses"],
                            "speed_mm_s": spec["speed_mm_s"], "move_s": move_s}
                    self.cancel.wait(options.get("settle_time_s", .15))
                    self.inspect(self._capture_for_position(time.monotonic()), "camera_capture")
                    plan = self.plan
                    if not plan:
                        steps.append({**step, "measured_progress_mm": None, "gap_after_mm": None,
                                      "check_error": self.state["plan_error"]})
                        raise ValueError(self.state["plan_error"] or "Pad could not be verified after reversing")
                    actual_progress = plan["positioning"]["leading_s_mm"] - before_s
                    steps.append({**step, "measured_progress_mm": actual_progress,
                                  "progress_error_mm": actual_progress + spec["distance_mm"],
                                  "gap_after_mm": plan["positioning"]["gap_to_target_mm"]})
                    if actual_progress > -min(back * .2, .2):
                        raise ValueError("Camera did not confirm the reverse movement; check slip and direction")
                    continue
                # Long approaches: the belt runs ~1-2 % long over 200+ mm, so stop short by
                # a margin that grows with distance (never less than the verify window), and
                # scale by the travel/command ratio learnt from earlier approaches.
                margin = max(window, options.get("approach_margin_fraction", .04) * gap)
                gain = self.approach_gain if gap > 50 else 1.0
                distance = (gap - margin) / gain if gap > window else min(2, gap * .75)
                ppm = self.config["conveyor"]["pulses_per_mm"]
                distance = math.floor(distance * ppm) / ppm
                if distance <= 0:
                    raise ValueError("Position tolerance is smaller than the belt pulse resolution")
                speed = self.config["conveyor"]["position_speed_mm_s"] if gap > window else fine_speed
                spec = self.make_move(distance, speed, budget)
                travelled += spec["distance_mm"]
                if travelled > budget:
                    raise ValueError(f"Camera-guided approach exceeds this pad's travel budget ({travelled:.0f} of {budget:.0f} mm)")
                before_s = plan["positioning"]["leading_s_mm"]
                moved_at = time.monotonic()
                self.move(spec)
                move_s = time.monotonic() - moved_at
                if self.cancel.is_set():
                    return
                step = {"step": iteration + 1, "kind": "approach" if iteration == 0 else "correction",
                        "gap_before_mm": gap, "commanded_mm": spec["distance_mm"], "pulses": spec["pulses"],
                        "speed_mm_s": spec["speed_mm_s"], "move_s": move_s, "approach_gain_used": gain if gap > window else 1.0}
                self.cancel.wait(options.get("settle_time_s", .15))
                image = self._capture_for_position(time.monotonic())
                self.inspect(image, "camera_capture")
                plan = self.plan
                if not plan:
                    # Keep the move in the record even when the check after it fails.
                    steps.append({**step, "measured_progress_mm": None, "gap_after_mm": None,
                                  "check_error": self.state["plan_error"]})
                    raise ValueError(self.state["plan_error"] or "Pad or stop line could not be verified")
                actual_progress = plan["positioning"]["leading_s_mm"] - before_s
                steps.append({**step, "measured_progress_mm": actual_progress,
                              "progress_error_mm": actual_progress - spec["distance_mm"],
                              "gap_after_mm": plan["positioning"]["gap_to_target_mm"]})
                if spec["distance_mm"] > 50 and actual_progress > 0:
                    # Learn the belt's long-move travel ratio (bounded), used by the next approach.
                    ratio = min(1.05, max(.95, actual_progress / spec["distance_mm"]))
                    self.approach_gain = .5 * self.approach_gain + .5 * ratio
                if actual_progress < min(distance * .2, .2):
                    raise ValueError("Camera did not confirm forward pad movement; check slip, direction and detection")
            raise ValueError("Pad did not reach the stop tolerance within the correction limit")
        except Exception as error:
            self.invalidate_plan()
            self.state["positioning"].update(status="verification_failed", steps=steps, error=str(error),
                                             elapsed_s=time.monotonic() - started)
            raise

    def cycle(self):
        if self.state["mode"] != "simulation":
            raise ValueError("Automatic acquisition is unavailable until the scanCONTROL SDK driver is installed. Use bounded conveyor controls or import a scanner export.")
        with self.lock:
            already_positioned = self.positioned_plan is not None
            plan = deepcopy(self.positioned_plan or self.plan)
            record = deepcopy(self.record)
            frame = self.frame.copy() if self.frame else None
            overlay = self.overlay.copy() if self.overlay is not None else None
            self.state["camera"]["live_detection"] = False
        if not plan or not record:
            raise ValueError("Inspect one full pad before starting the simulated cycle")
        if plan.get("scan_move") is None:
            raise ValueError(plan.get("scan_error") or "Scan cannot be planned for this pad")
        run_id = secrets.token_hex(8)
        folder = self.runs / run_id
        if not already_positioned and plan["position_move"]["pulses"]:
            self.animate_move(plan["position_move"], "positioning")
        if self.cancel.is_set():
            self.invalidate_plan()
            return
        self.event("Acquisition ready", "Simulated profiles · no scanner or Arduino commands")
        self.animate_move(plan["scan_move"], "scanning")
        if self.cancel.is_set():
            self.invalidate_plan()
            return
        with self.lock:
            self.state["phase"] = "analysing"
        manifest = simulate_scan(plan, folder)
        manifest["position_already_completed"] = already_positioned
        profiles = normalise_profiles([json.loads(line) for line in (folder / "profiles.jsonl").read_text().splitlines()])
        g = plan["geometry"]
        entry = plan["station"]["scan"]["laser_line_s_mm"] - g["s_max_mm"] - plan["position_move"]["distance_mm"]
        analysis = analyse(profiles, [g["t_min_mm"], g["t_max_mm"], entry, entry + g["length_along_belt_mm"]])
        write_json(folder / "inspection.json", record)
        write_json(folder / "plan.json", plan)
        write_json(folder / "analysis.json", analysis)
        if frame:
            frame.save(folder / "source.png")
        if overlay is not None:
            cv2.imwrite(str(folder / "overlay.jpg"), overlay)
        manifest.update(run_id=run_id, created_at=now(), source="simulation", summary=analysis["summary"])
        if self.cancel.is_set():
            manifest["status"] = "stopped"
            write_json(folder / "manifest.json", manifest)
            self.invalidate_plan()
            return
        manifest["status"] = "complete"
        write_json(folder / "manifest.json", manifest)
        with self.lock:
            self.analysis = analysis
            self.state.update(analysis=analysis, run_id=run_id, phase="complete", progress=1)
            self.state["conveyor"]["position_mm"] += (0 if already_positioned else plan["position_move"]["distance_mm"]) + plan["scan_move"]["distance_mm"]
        self.invalidate_plan()
        self.event("Inspection preview complete", f"{len(profiles)} synthetic profiles saved with the source frame and plan.", "success")

    def import_scan(self, raw, filename):
        profiles = import_profiles(raw, filename)
        result = analyse(profiles)
        if self.cancel.is_set():
            return
        run_id = secrets.token_hex(8)
        folder = self.runs / run_id
        folder.mkdir()
        (folder / "original_import.bin").write_bytes(raw)
        with (folder / "profiles.jsonl").open("w") as stream:
            for profile in profiles:
                stream.write(json.dumps(profile, allow_nan=False) + "\n")
        write_json(folder / "analysis.json", result)
        manifest = {"run_id": run_id, "created_at": now(), "source": "import", "original_filename": Path(filename).name,
                    "simulated": result["summary"]["simulated"], "hardware_commands_sent": False,
                    "summary": result["summary"], "files": ["original_import.bin", "profiles.jsonl", "analysis.json"]}
        write_json(folder / "manifest.json", manifest)
        with self.lock:
            self.analysis = result
            self.state.update(analysis=result, run_id=run_id, phase="complete", progress=1)
        self.event("Scanner export analysed", f"{len(profiles)} profiles · original file retained · imported provenance unverified", "success")

    def save_observation(self):
        with self.lock:
            if not self.record or self.frame is None:
                raise ValueError("Inspect a frame before saving an observation")
            self.state["camera"]["live_detection"] = False
            record, plan = deepcopy(self.record), deepcopy(self.plan)
            frame = self.frame.copy()
            overlay = self.overlay.copy()
            summary = deepcopy(self.state["inspection"])
        run_id = secrets.token_hex(8)
        folder = self.runs / run_id
        folder.mkdir()
        frame.save(folder / "source.png")
        cv2.imwrite(str(folder / "overlay.jpg"), overlay)
        write_json(folder / "inspection.json", record)
        if plan:
            write_json(folder / "plan.json", plan)
        write_json(folder / "manifest.json", {"run_id": run_id, "created_at": now(), "source": "vision",
                                             "inspection_summary": summary, "simulated": False,
                                             "hardware_commands_sent": False, "summary": record["summary"]})
        with self.lock:
            self.analysis = None
            self.state.update(run_id=run_id, analysis=None, phase="observation_saved")
        self.event("Observation saved", "Exact source, annotated frame, vision JSON and any current plan are in the bundle.", "success")

    def list_runs(self):
        result = []
        for folder in sorted(self.runs.iterdir(), reverse=True):
            path = folder / "manifest.json"
            if not path.is_file():
                continue
            try:
                manifest = json.loads(path.read_text())
                if manifest.get("run_id") != folder.name or manifest.get("status", "complete") != "complete":
                    continue
                result.append({k: manifest.get(k) for k in ("run_id", "created_at", "source", "simulated", "summary")})
            except (OSError, ValueError):
                continue
        return sorted(result, key=lambda r: r.get("created_at") or "", reverse=True)[:50]

    def run_folder(self, run_id):
        if len(run_id) != 16 or any(c not in "0123456789abcdef" for c in run_id):
            raise ValueError("Invalid run ID")
        folder = self.runs / run_id
        if not (folder / "manifest.json").is_file():
            raise ValueError("Run not found")
        return folder

    def load_run(self, run_id):
        folder = self.run_folder(run_id)
        result = json.loads((folder / "analysis.json").read_text()) if (folder / "analysis.json").is_file() else None
        manifest = json.loads((folder / "manifest.json").read_text())
        with self.lock:
            if self.state["busy"]:
                raise StationBusy("Finish the current action before opening a saved run")
            self.analysis = result
            self.state.update(analysis=result, run_id=run_id, phase="complete")
            self.invalidate_plan()
        self.event("Saved run opened", run_id)

    def close(self):
        if self.phone:
            self.phone.close()
            self.phone = None
        self.shutdown.set()
        self.stop()
        self.camera_stop.set()
        if self.camera_thread:
            self.camera_thread.join(timeout=3)
        self.executor.shutdown(wait=True, cancel_futures=True)
        if self.conveyor:
            self.conveyor.close()
