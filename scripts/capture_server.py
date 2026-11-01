"""Private-LAN, detector-only service for the Android collection app.

Images are decoded in memory and never saved by this service. The phone owns
capture storage. Raw predictions are assistance, not human annotations.
"""
from pathlib import Path
import argparse, base64, hashlib, hmac, io, json, secrets, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image, ImageOps

MAX_BODY = 16 * 1024 * 1024
MAX_PIXELS = 16_000_000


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


def make_handler(predictor, token, identity, settings):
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
            self.respond(200, {"ready": True, "model": identity, "settings": settings})
        def do_POST(self):
            if not self.authorised(): return self.respond(401, {"error": "Pairing token required"})
            if self.path != "/predict": return self.respond(404, {"error": "Not found"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY: return self.respond(413, {"error": "Invalid image request size"})
                self.connection.settimeout(30)
                payload = json.loads(self.rfile.read(length))
                request_id, raw, image = decode_request(payload)
            except Exception:
                return self.respond(400, {"error": "Invalid JPEG/JSON request"})
            if not lock.acquire(timeout=1): return self.respond(429, {"error": "Detector is busy; retry"})
            try:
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
    a = p.parse_args()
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
    server = ThreadingHTTPServer((a.host, a.port), make_handler(detector, token, detector.identity, settings))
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
