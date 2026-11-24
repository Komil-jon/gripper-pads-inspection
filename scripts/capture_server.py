"""Private-LAN capture service, optionally including fixed-model field inspection.

Images are decoded in memory and never saved by this service. The phone owns
capture storage. Raw predictions are assistance, not human annotations.
"""
from pathlib import Path
import argparse, base64, hashlib, hmac, io, json, secrets, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image, ImageOps

MAX_BODY = 25 * 1024 * 1024
MAX_PIXELS = 16_000_000


def profile_digest(profile):
    # JSONObject writes integral floating-point values as integers. Canonicalise
    # them before hashing so phone exports can independently verify this identity.
    def normalise(value):
        if isinstance(value, dict): return {k: normalise(v) for k, v in value.items()}
        if isinstance(value, list): return [normalise(v) for v in value]
        if isinstance(value, float) and value.is_integer(): return int(value)
        return value
    return hashlib.sha256(json.dumps(normalise(profile), sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def decode_request(payload):
    request_id = payload.get("request_id", "")
    if not isinstance(request_id, str) or not 1 <= len(request_id) <= 128:
        raise ValueError("request_id must contain 1-128 characters")
    encoded = payload.get("image_base64", "")
    if not isinstance(encoded, str):
        raise ValueError("image_base64 must be a string")
    if encoded.startswith("data:image/jpeg;base64,"):
        encoded = encoded.split(",", 1)[1]
    raw = base64.b64decode(encoded, validate=True)
    if not raw.startswith(b"\xff\xd8"):
        raise ValueError("A JPEG frame is required")
    with Image.open(io.BytesIO(raw)) as source:
        if source.width * source.height > MAX_PIXELS:
            raise ValueError("Image exceeds 16 megapixels")
        image = ImageOps.exif_transpose(source).convert("RGB")
        image.load()
    return request_id, raw, image


class Detector:
    def __init__(self, path, device, size, minimum_confidence, nms_iou):
        from ultralytics import YOLO
        self.model = YOLO(str(path))
        if len(self.model.names) != 1:
            raise ValueError("Use this project's one-class fingertip detector, not a generic COCO model")
        self.device, self.size = device, size
        self.minimum_confidence, self.nms_iou = minimum_confidence, nms_iou
        self.identity = {"name": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "architecture": "YOLO", "task": "target_fingertip_detection", "segmentation": False}

    def __call__(self, image):
        result = self.model.predict(source=image, device=self.device, imgsz=self.size,
                                    conf=self.minimum_confidence, iou=self.nms_iou,
                                    max_det=30, verbose=False)[0]
        return [{"bbox_xyxy": [float(v) for v in box], "confidence": float(score),
                 "class_id": int(cls), "class_name": str(self.model.names[int(cls)])}
                for box, score, cls in zip(result.boxes.xyxy.cpu().tolist(),
                                          result.boxes.conf.cpu().tolist(), result.boxes.cls.cpu().tolist())]


class FieldInspector:
    """Freeze the loaded three-stage model/threshold identity for a field session."""
    def __init__(self, pipeline):
        self.pipeline = pipeline
        if pipeline.damage is None:
            raise ValueError('Field testing needs the stage-3 damage model; install damage.pt first')
        c = pipeline.choice
        source = Path(__file__).resolve().parents[1] / 'src' / 'gripper_cv'
        implementation = hashlib.sha256()
        for path in sorted(source.glob('*.py')):
            implementation.update(path.name.encode() + path.read_bytes())
        from importlib.metadata import version, PackageNotFoundError
        versions={}
        for name in ['torch','torchvision','ultralytics','segmentation-models-pytorch']:
            try: versions[name]=version(name)
            except PackageNotFoundError: versions[name]='unknown'
        self.profile = {
            'detector_sha256': pipeline._sha(c.detector),
            'segmenter_sha256': pipeline._sha(c.segmenter),
            'damage_model_sha256': pipeline._sha(c.damage),
            'detector_confidence': pipeline.conf,
            'detector_image_size': getattr(pipeline.inspector, 'imgsz', 768),
            'segmentation_threshold': pipeline.threshold,
            'damage_threshold': pipeline.damage.threshold,
            'damage_threshold_source': pipeline.damage.info.get('threshold_source'),
            'implementation_sha256': implementation.hexdigest(),
            'stages': ['detection', 'contact_segmentation', 'surface_damage'],
            'model_folder': c.folder.name, 'device': str(pipeline.device),
            'runtime_versions': versions,
        }
        self.profile_id = profile_digest(self.profile)

    def __call__(self, image, raw_hash, request_id):
        from gripper_cv.pipeline import overlay_base64
        # The original JPEG hash identifies the actual phone bytes, not a re-encoded preview.
        record, overlay = self.pipeline.inspect(image, {'sha256': raw_hash, 'request_id': request_id})
        record.update(request_id=request_id, status='ok', image_sha256=raw_hash,
                      width=image.width, height=image.height,
                      inspection_profile=self.profile, inspection_profile_id=self.profile_id,
                      overlay_jpeg_base64=overlay_base64(overlay, max_side=1200))
        return record


def make_handler(predictor, token, identity, settings, inspector=None):
    lock = threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        server_version = "GripperCapture/0.1"
        def log_message(self, *_):
            pass  # Never log image payloads or pairing tokens.
        def respond(self, status, body):
            raw = json.dumps(body, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            try: self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError): pass
        def authorised(self):
            return hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + token)
        def do_GET(self):
            if not self.authorised(): return self.respond(401, {"error": "Pairing token required"})
            if self.path != "/health": return self.respond(404, {"error": "Not found"})
            self.respond(200, {"ready": True, "model": identity, "settings": settings,
                "field_inspection_ready": inspector is not None,
                "inspection_profile": inspector.profile if inspector else None,
                "inspection_profile_id": inspector.profile_id if inspector else None})
        def do_POST(self):
            if not self.authorised(): return self.respond(401, {"error": "Pairing token required"})
            if self.path not in ("/predict", "/inspect"): return self.respond(404, {"error": "Not found"})
            if self.path == '/inspect' and inspector is None:
                return self.respond(503, {'error': 'Three-stage inspection is off. Start Start_field_test_server.command on the Mac.'})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY: return self.respond(413, {"error": "Invalid image request size"})
                self.connection.settimeout(30)
                payload = json.loads(self.rfile.read(length))
                request_id, raw, image = decode_request(payload)
                expected = payload.get('expected_profile_id')
                if expected is not None and (not isinstance(expected, str) or len(expected) != 64):
                    raise ValueError('Invalid expected profile')
            except Exception:
                return self.respond(400, {"error": "Invalid JPEG/JSON request"})
            if not lock.acquire(timeout=1): return self.respond(429, {"error": "Detector is busy; retry"})
            try:
                if self.path == '/inspect':
                    if expected is not None and expected != inspector.profile_id:
                        return self.respond(409, {'error': 'Models or thresholds changed. Start a new field-test session; this photo remains saved.'})
                    return self.respond(200, inspector(image, hashlib.sha256(raw).hexdigest(), request_id))
                started = time.perf_counter()
                predictions = predictor(image)
                result = {"request_id": request_id, "status": "ok", "image_sha256": hashlib.sha256(raw).hexdigest(),
                          "width": image.width, "height": image.height,
                          "coordinate_system": "upright decoded JPEG pixels; top-left origin; xyxy boxes",
                          "predictions": predictions, "model": identity, "settings": settings,
                          "inference_ms": (time.perf_counter() - started) * 1000,
                          "annotation_status": "unlabelled", "note": "Predictions are not ground-truth labels"}
                self.respond(200, result)
            except Exception:
                self.respond(500, {"error": "Detector inference failed; inspect the local server environment"})
            finally:
                lock.release()
    return Handler


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--detector", type=Path, default=Path("weights/detector.pt"))
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8766)
    p.add_argument("--device", default="auto")
    p.add_argument("--size", type=int, default=768)
    p.add_argument("--minimum-confidence", type=float, default=0.05)
    p.add_argument("--nms-iou", type=float, default=0.7)
    p.add_argument("--token-file", type=Path, default=Path(".capture-server-token"))
    p.add_argument('--inspection', action='store_true', help='Enable all three stages for field tests')
    p.add_argument('--model-dir', type=Path, help='Field-test models (defaults to weights/active.json)')
    p.add_argument('--inspection-confidence', type=float, help='Freeze a detector threshold for field tests')
    a = p.parse_args()
    if not 256 <= a.size <= 2048 or a.size % 32: p.error("Detector size must be a multiple of 32 from 256 to 2048")
    if not a.detector.is_file(): p.error("Missing detector. Install the reviewed-v2 weights or pass --detector /path/to/best.pt")
    if not 0 < a.minimum_confidence < 1 or not 0 < a.nms_iou < 1: p.error("Confidence/IoU must be between 0 and 1")
    if a.device == "auto":
        import torch
        a.device = "mps" if torch.backends.mps.is_available() else "0" if torch.cuda.is_available() else "cpu"
    token = a.token_file.read_text().strip() if a.token_file.exists() else secrets.token_urlsafe(24)
    if not token: p.error("Pairing token file is empty")
    if not a.token_file.exists():
        import os
        fd = os.open(str(a.token_file), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f: f.write(token)
    detector = Detector(a.detector, a.device, a.size, a.minimum_confidence, a.nms_iou)
    settings = {"imgsz": a.size, "minimum_confidence": a.minimum_confidence, "nms_iou": a.nms_iou, "device": a.device}
    inspector = None
    if a.inspection:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
        from gripper_cv.pipeline import InspectionPipeline
        import torch
        torch.set_num_threads(4)
        if a.inspection_confidence is not None and not 0 <= a.inspection_confidence <= 1:
            p.error('Inspection confidence must be between 0 and 1')
        inspector = FieldInspector(InspectionPipeline.from_args(
            model_dir=a.model_dir, conf=a.inspection_confidence, device=a.device, imgsz=a.size))
        print(inspector.pipeline.describe(), flush=True)
        print('Field inspection profile: ' + inspector.profile_id, flush=True)
    server = ThreadingHTTPServer((a.host, a.port), make_handler(detector, token, detector.identity, settings, inspector))
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9)); address = s.getsockname()[0]
    except OSError: address = "YOUR-MAC-WIFI-IP"
    print(f"Phone server URL: http://{address}:{a.port}\nPairing token: {token}\nModel SHA256: {detector.identity['sha256']}", flush=True)
    print("Keep this terminal open. Same trusted Wi-Fi only. Photos are processed in memory; this service does not store them.", flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()


if __name__ == "__main__": main()
