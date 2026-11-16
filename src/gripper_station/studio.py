"""Local station coordinator. Device ownership and long actions live off HTTP threads."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timezone
import io
import json
import platform
from pathlib import Path
import secrets
import threading
import time

import cv2
import numpy as np
from PIL import Image

from .acquisition import simulate_scan
from .planning import move_spec, plan_scan, positive
from .surface import analyse, import_profiles, normalise_profiles

ROOT = Path(__file__).resolve().parents[2]


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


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
        self.frame = None
        self.jpeg = None
        self.record = None
        self.overlay = None
        self.plan = None
        self.analysis = None
        self.pipeline = None
        self.pipeline_factory = pipeline_factory
        self.conveyor_factory = conveyor_factory
        self.conveyor = None
        self.output = Path(output or ROOT / "outputs/studio")
        self.runs = self.output / "runs"
        self.runs.mkdir(parents=True, exist_ok=True)
        saved_config = self.output / "station.local.json"
        self.config = json.loads(Path(config or (saved_config if saved_config.is_file() else ROOT / "configs/station/fixed.example.json")).read_text())
        self.token = secrets.token_hex(24)
        self.state = {"mode": "simulation", "phase": "idle", "busy": False, "operation": None, "progress": 0,
                      "error": None, "model": {"status": "not_loaded", "name": "active model", "stages": []},
                      "camera": {"connected": False, "index": 0, "live_detection": False, "source": "dataset_preview", "fps": 0},
                      "conveyor": {"connected": False, "port": None, "position_mm": 0, "position_known": True,
                                   "position_source": "simulation", "last_move": None},
                      "scanner": {"connected": False, "backend": "unavailable", "model": "scanCONTROL 2700/100"},
                      "inspection": None, "plan": None, "plan_error": None, "analysis": None, "run_id": None,
                      "events": [], "started_at": now()}
        self.event("Station ready", "Choose a dataset frame or connect your camera.")

    def event(self, title, detail="", kind="info"):
        with self.lock:
            self.state["events"].append({"time": now(), "title": title, "detail": detail, "kind": kind})
            self.state["events"] = self.state["events"][-60:]

    def snapshot(self):
        with self.lock:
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
            self.state["plan"] = None
            self.state["plan_error"] = "Capture a stationary frame to calculate a new position."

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
                self.state["model"] = {"status": "ready", "name": c.folder.name, "confidence": self.pipeline.conf,
                                       "stages": ["Detection", "Contact surface"] + (["Surface anomaly"] if self.pipeline.damage else [])}
            self.event("Vision models ready", f"{c.folder.name} · existing trained detector and segmenter")
        return self.pipeline

    def inspect(self, image, source="photo", demo_geometry=False):
        with self.model_lock:
            pipeline = self.get_pipeline()
            record, overlay = pipeline.inspect(image, {"source": source})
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
        plan, error = None, None
        try:
            plan = plan_scan(record, config)
        except (ValueError, KeyError) as problem:
            error = str(problem)
        _, encoded = cv2.imencode(".jpg", overlay, [cv2.IMWRITE_JPEG_QUALITY, 87])
        with self.lock:
            self.record, self.overlay, self.plan = record, overlay, plan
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
            self.state["camera"]["frame_version"] = time.time_ns()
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
        if type(index) is not int or not 0 <= index <= 12:
            raise ValueError("Camera index must be 0–12")
        if self.camera_thread and self.camera_thread.is_alive():
            raise ValueError("Disconnect the current camera first")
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
                    self.state["camera"].update(connected=True, index=index, live_detection=live, source="camera")
                self.event("Camera connected", f"Camera {index}; coordinates refer to the full source frame.")
                last_detection, last_preview = 0, 0
                while not self.camera_stop.is_set() and not self.shutdown.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        raise ValueError("Camera stopped returning frames")
                    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    with self.camera_lock:
                        self.camera_frame = image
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
                            self.state["camera"]["frame_version"] = time.time_ns()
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

    def capture(self):
        with self.camera_lock:
            image = getattr(self, "camera_frame", None)
            if image is None or not self.state["camera"]["connected"]:
                raise ValueError("Connect a camera before capturing")
            image = image.copy()
        with self.lock:
            self.state["camera"]["live_detection"] = False
        self.inspect(image, "camera_capture")

    def disconnect_camera(self):
        self.camera_stop.set()
        self.invalidate_plan()
        if self.camera_thread:
            self.camera_thread.join(timeout=4)
            if self.camera_thread.is_alive():
                raise ValueError("Camera is still closing; wait before reconnecting")
        self.event("Camera disconnected", "The last inspected frame remains available.")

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

    def update_config(self, config):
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
        with self.lock:
            if self.state["busy"]:
                raise StationBusy("Configuration cannot change during an operation")
            self.config = deepcopy(config)
            write_json(self.output / "station.local.json", self.config)
            self.invalidate_plan()
        self.event("Station configuration saved", "Recapture the pad before positioning.")

    def connect_conveyor(self, port):
        if self.state["mode"] != "hardware":
            raise ValueError("Choose hardware mode to connect an Arduino")
        if self.conveyor:
            raise ValueError("Arduino is already connected")
        from .conveyor import SerialConveyor
        # Only ports discovered on this computer may be opened from the UI.
        if port not in [p["device"] for p in self.ports()]:
            raise ValueError("Select an available serial port")
        self.conveyor = (self.conveyor_factory or SerialConveyor)(port)
        with self.lock:
            self.state["conveyor"].update(connected=True, port=port, position_known=False, position_mm=None)
        self.event("Arduino connected", "Bounded-move firmware handshake verified; absolute belt position is unknown.")

    @staticmethod
    def ports():
        try:
            from serial.tools import list_ports
            return [{"device": p.device, "description": p.description} for p in list_ports.comports()]
        except ImportError:
            return []

    def make_move(self, distance, speed):
        belt = self.config["conveyor"]
        spec = move_spec(distance, speed, belt["acceleration_mm_s2"], belt["pulses_per_mm"])
        if spec["distance_mm"] > belt["max_cycle_travel_mm"] or spec["speed_mm_s"] > belt["position_speed_mm_s"]:
            raise ValueError("Move exceeds the configured travel or speed limit")
        return spec

    def move(self, spec):
        hardware = self.state["mode"] == "hardware"
        if hardware and (self.conveyor is None or self.config["conveyor"].get("calibrated") is not True):
            raise ValueError("Connect the Arduino and load measured belt calibration before moving")
        self.invalidate_plan()
        with self.lock:
            self.state["conveyor"]["last_move"] = spec
            self.state["camera"]["live_detection"] = False
        self.event("Conveyor move started", f"{spec['distance_mm']:.2f} mm at {spec['speed_mm_s']:.2f} mm/s" + (" · simulated" if not hardware else ""))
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
                belt["position_mm"] += spec["distance_mm"]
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
            if plan["simulation_only"] or not record.get("image") or self.state["inspection"]["source"] != "camera_capture" or time.monotonic() - self.inspected_at > 30:
                raise ValueError("Hardware positioning requires a fresh stationary camera capture and measured camera/belt calibration")
        self.move(plan["position_move"])

    def cycle(self):
        if self.state["mode"] != "simulation":
            raise ValueError("Automatic acquisition is unavailable until the scanCONTROL SDK driver is installed. Use bounded conveyor controls or import a scanner export.")
        with self.lock:
            plan = deepcopy(self.plan)
            record = deepcopy(self.record)
            frame = self.frame.copy() if self.frame else None
            overlay = self.overlay.copy() if self.overlay is not None else None
            self.state["camera"]["live_detection"] = False
        if not plan or not record:
            raise ValueError("Inspect one full pad before starting the simulated cycle")
        run_id = secrets.token_hex(8)
        folder = self.runs / run_id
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
            self.state["conveyor"]["position_mm"] += plan["position_move"]["distance_mm"] + plan["scan_move"]["distance_mm"]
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
        self.shutdown.set()
        self.stop()
        self.camera_stop.set()
        if self.camera_thread:
            self.camera_thread.join(timeout=3)
        self.executor.shutdown(wait=True, cancel_futures=True)
        if self.conveyor:
            self.conveyor.close()
