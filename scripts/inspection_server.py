"""Local HTTP API for the three-stage inspection pipeline.

  GET  /health                 -> models, stages, confidence, damage threshold
  POST /inspect                -> inspection JSON (same schema as inspect_image.py)

POST body, either:
  * raw image bytes with Content-Type image/jpeg or image/png, or
  * JSON {"image_base64": "...", "request_id": "optional", "include_overlay": true}
Query options: ?overlay=0 omits the annotated picture, ?save=1 also writes the
source/overlay/JSON into --save-dir.

The response contains every pad's box, body and contact masks (exact RLE +
contours), surface_damage per pad, an overall summary/verdict and, unless
disabled, "overlay_jpeg_base64": the annotated picture.

Default bind is 127.0.0.1 (this Mac only, no token). With --host 0.0.0.0 a
bearer token from --token-file is required, as for the capture server.
"""

from pathlib import Path
import argparse, base64, hmac, io, json, secrets, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from PIL import Image, ImageOps

MAX_BODY = 25 * 1024 * 1024
MAX_PIXELS = 16_000_000


def decode_image(raw):
    if not (raw.startswith(b"\xff\xd8") or raw.startswith(b"\x89PNG")):
        raise ValueError("Send a JPEG or PNG image")
    with Image.open(io.BytesIO(raw)) as source:
        if source.width * source.height > MAX_PIXELS:
            raise ValueError("Image exceeds 16 megapixels")
        image = ImageOps.exif_transpose(source).convert("RGB")
        image.load()
    return image


def parse_body(content_type, body):
    """Return (image, request_id, include_overlay or None)."""
    if content_type.startswith("application/json"):
        payload = json.loads(body)
        encoded = payload.get("image_base64")
        if not isinstance(encoded, str):
            raise ValueError("image_base64 must be a string")
        if encoded.startswith("data:"):
            encoded = encoded.split(",", 1)[1]
        request_id = payload.get("request_id")
        if request_id is not None and (not isinstance(request_id, str) or len(request_id) > 128):
            raise ValueError("request_id must be a string of at most 128 characters")
        return decode_image(base64.b64decode(encoded, validate=True)), request_id, payload.get("include_overlay")
    return decode_image(body), None, None


def make_handler(pipeline, token, save_dir):
    from gripper_cv.pipeline import overlay_base64

    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "GripperInspection/1.0"

        def log_message(self, *_):
            pass  # never log images or tokens

        def respond(self, status, body):
            raw = json.dumps(body, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            try:
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def authorised(self):
            return token is None or hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + token)

        def do_GET(self):
            if not self.authorised():
                return self.respond(401, {"error": "Bearer token required"})
            if urlparse(self.path).path != "/health":
                return self.respond(404, {"error": "Not found; use GET /health or POST /inspect"})
            c = pipeline.choice
            self.respond(200, {
                "ready": True, "model_folder": c.folder.name, "run_id": c.run_id,
                "detector": c.detector.name, "segmenter": c.segmenter.name,
                "damage_model": c.damage.name if c.damage else None,
                "damage_threshold": pipeline.damage.threshold if pipeline.damage else None,
                "detector_confidence": pipeline.conf, "device": str(pipeline.device),
                "stages": ["detection", "contact_segmentation"] + (["surface_damage"] if pipeline.damage else []),
            })

        def do_POST(self):
            if not self.authorised():
                return self.respond(401, {"error": "Bearer token required"})
            url = urlparse(self.path)
            if url.path != "/inspect":
                return self.respond(404, {"error": "Not found; use POST /inspect"})
            query = parse_qs(url.query)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    return self.respond(413, {"error": "Body must be 1 byte to 25 MB"})
                self.connection.settimeout(30)
                image, request_id, include = parse_body(
                    self.headers.get("Content-Type", ""), self.rfile.read(length))
            except Exception as error:  # noqa: BLE001 - report bad input, never crash
                return self.respond(400, {"error": f"Invalid request: {error}"})
            if include is None:
                include = query.get("overlay", ["1"])[0] != "0"
            if not lock.acquire(timeout=30):
                return self.respond(429, {"error": "Busy; retry"})
            try:
                if save_dir is not None and query.get("save", ["0"])[0] == "1":
                    from inspect_image import save_inspection

                    name = save_dir / f"api_{time.strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(3)}.json"
                    record, overlay_path = save_inspection(pipeline, image, name, {"request_id": request_id})
                    import cv2
                    overlay = cv2.imread(str(overlay_path))
                    record["saved_json"] = str(name)
                else:
                    record, overlay = pipeline.inspect(image, {"request_id": request_id, "file": None})
                if include:
                    record["overlay_jpeg_base64"] = overlay_base64(overlay)
                self.respond(200, record)
            except Exception as error:  # noqa: BLE001
                self.respond(500, {"error": f"Inspection failed: {type(error).__name__}: {error}"})
            finally:
                lock.release()

    return Handler


def main():
    from inspect_image import add_model_args, build_pipeline

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_model_args(p)
    p.add_argument("--host", default="127.0.0.1", help="127.0.0.1 = this Mac only; 0.0.0.0 = LAN with token")
    p.add_argument("--port", type=int, default=8770)
    p.add_argument("--token-file", type=Path, default=Path(".inspection-server-token"))
    p.add_argument("--save-dir", type=Path, default=Path("outputs/api"),
                   help="Where ?save=1 writes JSON + pictures")
    a = p.parse_args()
    pipeline = build_pipeline(a, p)
    token = None
    if a.host not in ("127.0.0.1", "localhost"):
        if a.token_file.exists():
            token = a.token_file.read_text().strip()
        else:
            import os
            token = secrets.token_urlsafe(24)
            fd = os.open(str(a.token_file), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(token)
        if not token:
            p.error("Token file is empty")
    server = ThreadingHTTPServer((a.host, a.port), make_handler(pipeline, token, a.save_dir))
    shown = a.host
    if a.host == "0.0.0.0":
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("192.0.2.1", 9))
                shown = s.getsockname()[0]
        except OSError:
            shown = "YOUR-MAC-IP"
    print(f"Inspection API: http://{shown}:{a.port}  (POST /inspect, GET /health)", flush=True)
    if token:
        print(f"Bearer token: {token}", flush=True)
    print("Example: curl -s -X POST --data-binary @photo.jpg -H 'Content-Type: image/jpeg' "
          f"http://127.0.0.1:{a.port}/inspect > result.json", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
