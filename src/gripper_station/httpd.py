"""Loopback-only HTTP transport for the local station studio."""

import hmac
import io
import json
import mimetypes
from pathlib import Path
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from PIL import Image, ImageOps

from .studio import ROOT, StationBusy

WEB = ROOT / "web/studio"
MAX_BODY = 25 * 1024 * 1024
DOWNLOADS = {"manifest.json", "analysis.json", "inspection.json", "plan.json", "profiles.jsonl", "points.csv",
             "source.png", "overlay.jpg", "original_import.bin"}


def decode_image(raw):
    if not (raw.startswith(b"\xff\xd8") or raw.startswith(b"\x89PNG")):
        raise ValueError("Choose a JPEG or PNG image")
    with Image.open(io.BytesIO(raw)) as image:
        if image.width * image.height > 16_000_000:
            raise ValueError("Image exceeds 16 megapixels")
        return ImageOps.exif_transpose(image).convert("RGB")


def make_handler(studio):
    class Handler(BaseHTTPRequestHandler):
        server_version = "GripperStudio/1.0"

        def log_message(self, *_):
            pass

        def respond(self, status, data, content_type="application/json", filename=None):
            if content_type == "application/json" and not isinstance(data, (bytes, bytearray)):
                data = json.dumps(data, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def local_request(self):
            host = self.headers.get("Host", "")
            allowed = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            if host not in allowed:
                self.respond(403, {"error": "This station accepts local hostnames only"})
                return False
            return True

        def do_GET(self):
            if not self.local_request():
                return
            path = urlparse(self.path).path
            try:
                if path in ("/", "/index.html"):
                    content = (WEB / "index.html").read_text().replace("__STATION_TOKEN__", studio.token)
                    return self.respond(200, content.encode(), "text/html; charset=utf-8")
                if path in ("/app.js", "/field-tests.js", "/style.css", "/vendor/fontawesome/icons.svg"):
                    local = WEB / path.lstrip("/")
                    return self.respond(200, local.read_bytes(), mimetypes.guess_type(str(local))[0] or "application/octet-stream")
                if path == "/api/state":
                    return self.respond(200, studio.snapshot())
                if path in ('/api/trials', '/api/trials.csv'):
                    from .evaluation import trials, summary, csv_bytes
                    rows = trials(studio)
                    if path.endswith('.csv'):
                        return self.respond(200, csv_bytes(rows), 'text/csv', 'station-trials.csv')
                    pending = studio.output / 'trial-pending.json'
                    return self.respond(200, {'rows': rows, 'groups': summary(rows),
                        'pending': json.loads(pending.read_text())['inspection'] if pending.exists() else None})
                if path == "/health":
                    return self.respond(200, {"ready": True, "mode": studio.state["mode"], "busy": studio.state["busy"]})
                if path == "/api/ports":
                    import importlib.util
                    return self.respond(200, {"ports": studio.ports(), "serial_available": importlib.util.find_spec("serial") is not None})
                if path == "/api/analysis":
                    return self.respond(200, studio.analysis)
                if path == "/api/inspection":
                    return self.respond(200, studio.record, filename="inspection.json")
                if path == "/api/config":
                    return self.respond(200, studio.config, filename="station.json")
                if path == '/api/field-tests':
                    return self.respond(200, {'batches':studio.field_tests.list()})
                if path.startswith('/api/field-tests/'):
                    parts=path.split('/');batch=parts[3]
                    if len(parts)==4:return self.respond(200,studio.field_tests.summary(batch))
                    if len(parts)==5 and parts[4]=='sweep':return self.respond(200,studio.field_tests.sweep_summary(batch))
                    if len(parts)==5 and parts[4]=='export.zip':return self.respond(200,studio.field_tests.export(batch),'application/zip',batch+'-reviews.zip')
                    if len(parts)==6 and parts[4]=='captures':return self.respond(200,studio.field_tests.capture(batch,parts[5]))
                    if len(parts)==7 and parts[4]=='captures' and parts[6] in ('image','overlay','inspection'):
                        data=studio.field_tests.asset(batch,parts[5],parts[6]);kind='application/json' if parts[6]=='inspection' else 'image/jpeg'
                        return self.respond(200,data,kind)
                    raise ValueError('Unknown field-test route')
                if path == "/api/frame.jpg":
                    with studio.lock:
                        frame = studio.jpeg
                        if "raw=1" in urlparse(self.path).query and studio.frame is not None:
                            out = io.BytesIO()
                            studio.frame.save(out, format="JPEG", quality=88)
                            frame = out.getvalue()
                    return self.respond(200, frame or (ROOT / "examples/syn_0001/rgb.jpg").read_bytes(), "image/jpeg")
                if path.startswith("/api/runs/"):
                    parts = path.split("/")
                    if len(parts) != 5:
                        raise ValueError("Invalid run download")
                    folder = studio.run_folder(parts[3])
                    filename = parts[4]
                    if filename == "bundle.zip":
                        out = io.BytesIO()
                        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
                            for candidate in sorted(folder.iterdir()):
                                if candidate.name in DOWNLOADS and candidate.is_file():
                                    archive.write(candidate, candidate.name)
                        return self.respond(200, out.getvalue(), "application/zip", f"gripper-{parts[3]}.zip")
                    if filename not in DOWNLOADS:
                        raise ValueError("Unknown run file")
                    data = (folder / filename).read_bytes()
                    return self.respond(200, data, mimetypes.guess_type(filename)[0] or "application/octet-stream", filename)
                return self.respond(404, {"error": "Not found"})
            except (ValueError, FileNotFoundError, KeyError) as error:
                return self.respond(404, {"error": str(error)})

        def do_POST(self):
            if not self.local_request():
                return
            origin = self.headers.get("Origin")
            allowed_origins = {f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}"}
            if (origin is not None and origin not in allowed_origins) or not hmac.compare_digest(self.headers.get("X-Station-Token", "").encode(), studio.token.encode()):
                return self.respond(403, {"error": "Open this station page locally before sending commands"})
            path = urlparse(self.path).path
            try:
                length = int(self.headers.get("Content-Length", "0"))
                limit=256*1024*1024 if path=='/api/field-tests/import' else MAX_BODY
                if not 0 <= length <= limit:
                    return self.respond(413, {"error": "Request too large (field ZIP: 256 MB; other requests: 25 MB)"})
                self.connection.settimeout(30)
                raw = self.rfile.read(length)
                payload = json.loads(raw or b"{}") if path not in ("/api/inspect", "/api/scan/import", '/api/field-tests/import') else None
                if payload is not None and not isinstance(payload, dict):
                    raise ValueError("Send a JSON object")
                if path == '/api/field-tests/import':
                    result=studio.field_tests.import_zip(raw,unquote(self.headers.get('X-Filename','field-test.zip'))[:200])
                    return self.respond(200,result)
                elif path == '/api/field-tests/review':
                    return self.respond(200,studio.field_tests.save(payload['batch_id'],payload))
                elif path == '/api/field-tests/reviews/import':
                    return self.respond(200,studio.field_tests.import_reviews(payload['batch_id'],payload['reviews'],payload['expected_revision']))
                elif path == '/api/field-tests/sweep':
                    batch=payload['batch_id']
                    size=payload.get('imgsz',768)
                    if type(size) is not int or size not in (768,1024,1280):raise ValueError('Choose detector input 768, 1024 or 1280')
                    studio.field_tests.folder(batch)
                    def compare():
                        from gripper_cv.coordinates import file_sha256
                        with studio.model_lock:
                            pipeline=studio.get_pipeline()
                            def predict(image,floor):
                                result=pipeline.inspector.detector.predict(image,conf=floor,imgsz=size,max_det=20,device=str(pipeline.device),verbose=False)[0]
                                return [{'detection_bbox_xyxy_px':b.tolist(),'detection_score':float(s)} for b,s in zip(result.boxes.xyxy.cpu().numpy(),result.boxes.conf.cpu().numpy())]
                            studio.field_tests.sweep(batch,predict,file_sha256(pipeline.choice.detector),{'device':str(pipeline.device),'source':'local_studio','imgsz':size})
                        studio.event('Field detector sweep complete','Separate comparison saved. Original predictions are unchanged.')
                    studio.submit('field_threshold_comparison',compare)
                elif path == "/api/stop":
                    studio.stop()
                elif path == "/api/mode":
                    studio.set_mode(payload["mode"])
                elif path == "/api/config":
                    studio.update_config(payload)
                elif path == "/api/calibration/stop-line":
                    studio.define_stop_line(payload["points_xy_px"], payload["image_size_px"], payload["frame_version"],
                                            payload.get("clearance_mm", 2), payload.get("tolerance_mm", .5))
                elif path == "/api/demo":
                    studio.submit("inspecting", studio.demo)
                elif path == "/api/observation/save":
                    studio.submit("saving", studio.save_observation)
                elif path == "/api/inspect":
                    image = decode_image(raw)
                    if studio.state["camera"]["connected"]:
                        raise ValueError("Disconnect the camera before inspecting an uploaded photo")
                    studio.submit("inspecting", lambda: studio.inspect(image, "uploaded_photo"))
                elif path == "/api/camera/connect":
                    if payload.get('kind', 'usb') == 'phone':
                        studio.submit('connecting_camera', lambda: studio.start_phone(live=payload.get('live_detection', True) is True))
                    elif payload.get('kind', 'usb') == 'usb':
                        studio.submit("connecting_camera", lambda: studio.start_camera(payload.get("index", 0), payload.get("live_detection", True) is True))
                    else:
                        raise ValueError('Choose USB or phone camera')
                elif path == '/api/trials':
                    from .evaluation import record_trial
                    studio.submit('recording_trial', lambda: record_trial(studio, payload))
                elif path == '/api/trials/start':
                    from .evaluation import begin_trial
                    studio.submit('starting_trial', lambda: begin_trial(studio))
                elif path == '/api/calibration/fit':
                    from .calibration import calibrate
                    from copy import deepcopy
                    if studio.state['busy']:
                        raise StationBusy('Finish the current operation before calibration')
                    if not studio.frame or studio.state['camera']['source'] != 'camera_capture':
                        raise ValueError('Capture & hold a frame before calibration')
                    points = payload['points']
                    if points['image_size_px'] != list(studio.frame.size):
                        raise ValueError('Calibration must match the held stream resolution')
                    config = deepcopy(studio.config)
                    config['camera'] = calibrate(points, float(payload['max_error_mm']))
                    if studio.phone:
                        config['camera']['input_source'] = 'phone:' + str(studio.state['camera'].get('camera_id'))
                    config.setdefault('positioning', {})['stop_line'] = None
                    studio.update_config(config)
                elif path == '/api/calibration/belt':
                    from copy import deepcopy
                    if studio.state['busy']:
                        raise StationBusy('Finish motion before changing calibration')
                    samples = payload['samples']
                    if not isinstance(samples, list) or not 3 <= len(samples) <= 100:
                        raise ValueError('Provide 3–100 independent pulse/displacement measurements')
                    from .planning import positive
                    distances = [positive(s['actual_mm'], 'measured displacement') for s in samples]
                    pulses = [s['pulses'] for s in samples]
                    if any(type(p) is not int or p <= 0 for p in pulses):
                        raise ValueError('Pulse counts must be positive integers')
                    config = deepcopy(studio.config)
                    config['conveyor'].update(calibrated=True, pulses_per_mm=sum(pulses)/sum(distances), calibration_samples=samples)
                    studio.update_config(config)
                elif path == "/api/camera/disconnect":
                    studio.submit("disconnecting_camera", studio.disconnect_camera)
                elif path == "/api/camera/capture":
                    studio.submit("inspecting", studio.capture)
                elif path == "/api/camera/detection":
                    with studio.lock:
                        studio.state["camera"]["live_detection"] = payload.get("enabled") is True
                        studio.invalidate_plan()
                elif path == "/api/conveyor/connect":
                    studio.submit("connecting_arduino", lambda: studio.connect_conveyor(payload["port"]))
                elif path == "/api/conveyor/disconnect":
                    def disconnect():
                        if studio.conveyor:
                            studio.conveyor.stop()
                            studio.conveyor.close()
                            studio.conveyor = None
                        with studio.lock:
                            studio.state["conveyor"].update(connected=False, port=None)
                    studio.submit("disconnecting_arduino", disconnect)
                elif path == "/api/conveyor/move":
                    spec = studio.make_move(payload["distance_mm"], payload["speed_mm_s"])
                    studio.submit("moving", lambda: studio.move(spec))
                elif path == "/api/position":
                    studio.submit("positioning", studio.position)
                elif path == "/api/cycle":
                    studio.submit("cycle", studio.cycle)
                elif path == "/api/scan/import":
                    filename = unquote(self.headers.get("X-Filename", "profiles.jsonl"))[:200]
                    studio.submit("analysing", lambda: studio.import_scan(raw, filename))
                elif path == "/api/runs/open":
                    studio.load_run(payload["run_id"])
                else:
                    return self.respond(404, {"error": "Unknown action"})
                return self.respond(202 if studio.state["busy"] else 200, {"accepted": True})
            except StationBusy as error:
                return self.respond(409, {"error": str(error)})
            except (ValueError, TypeError, KeyError, OSError, zipfile.BadZipFile) as error:
                return self.respond(400, {"error": str(error)})

    return Handler


def create_server(studio, port=8771):
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(studio))
    server.daemon_threads = True
    return server
