"""Authenticated camera-only LAN receiver. Never exposes station commands."""
import base64
import hmac
import io
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image, ImageOps


def lan_addresses():
    """Private IPv4 addresses of this Mac that a phone on the same Wi-Fi can reach."""
    import ipaddress
    import socket
    import subprocess
    found = []
    try:  # primary route; no packet is sent for a UDP connect
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(('10.255.255.255', 1))
            found.append(probe.getsockname()[0])
    except OSError:
        pass
    for interface in ('en0', 'en1'):
        try:
            value = subprocess.run(['ipconfig', 'getifaddr', interface], capture_output=True, text=True, timeout=2).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            value = ''
        if value:
            found.append(value)
    result = []
    for value in found:
        try:
            address = ipaddress.ip_address(value)
        except ValueError:
            continue
        if address.is_private and not address.is_loopback and value not in result:
            result.append(value)
    return result


def setup_text(port, token, addresses):
    urls = [f'http://{a}:{port}' for a in addresses] or [f'http://<Mac Wi-Fi IP>:{port}']
    lines = ['', '=== Phone camera setup (Gripper Field Test app 0.5.1) ===',
             '0. In Studio: Control -> Device connections -> "Mobile camera · Wi-Fi" -> Connect camera',
             '   (the phone receiver only listens after this).',
             '1. Phone and Mac on the same Wi-Fi / hotspot.',
             '2. App -> "Setup & pads" -> Mac server URL:  ' + urls[0]]
    lines += ['   (other Mac address: ' + u + ')' for u in urls[1:]]
    lines += ['3. App -> "Setup & pads" -> Pairing token:   ' + token,
              '4. Tap "Save & test connection". If it offers "Use HTTP for the local Mac server", tap it.',
              '5. Collect tab -> "Start live preview" -> "Start / stop station stream". Studio then shows the stream size.',
              '   Keep "Live detector" unticked, the screen on and the phone fixed on the mount.',
              'This token is kept across Studio restarts (outputs/studio/phone_token.txt; delete it for a new one).', '']
    return '\n'.join(lines)


def stream_key(identity):
    """Stream geometry from '<device id>:<w>:<h>:<mode>'; ids without that form compare whole."""
    parts = str(identity).split(':')
    return parts[1:] if len(parts) >= 4 else parts


class PhoneCamera:
    def __init__(self, studio, port=8772, token=None):
        self.studio, self.token = studio, token or secrets.token_urlsafe(24)
        self.lock = threading.Lock()
        self.pending = None
        self.latest = None
        self.identity = None
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def reply(self, status, value):
                raw = json.dumps(value, allow_nan=False).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                try: self.wfile.write(raw)
                except (BrokenPipeError, ConnectionResetError): pass
            def authorised(self):
                return hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer ' + receiver.token)
            def do_GET(self):
                if not self.authorised(): return self.reply(401, {'error': 'Phone pairing token required'})
                if self.path != '/health': return self.reply(404, {'error': 'Camera-only service'})
                self.reply(200, {'ready': True, 'station_camera': True, 'field_inspection_ready': False,
                                 'model': {'name': 'Studio camera input'}, 'settings': {}})
            def do_POST(self):
                if not self.authorised(): return self.reply(401, {'error': 'Phone pairing token required'})
                if self.path not in ('/station/next', '/station/frame'):
                    return self.reply(404, {'error': 'Select Station camera in the updated phone app'})
                try:
                    n = int(self.headers.get('Content-Length', '0'))
                    if not 0 < n <= 6 * 1024 * 1024: return self.reply(413, {'error': 'Frame too large'})
                    self.connection.settimeout(5)
                    payload = json.loads(self.rfile.read(n))
                    if not isinstance(payload, dict): raise ValueError('Send a JSON object')
                    if self.path == '/station/next':
                        result = receiver.next()
                    else:
                        result = receiver.receive(payload)
                    self.reply(200, result)
                except (ValueError, KeyError, TypeError, OSError) as error:
                    self.reply(400, {'error': str(error)})
        self.server = ThreadingHTTPServer(('0.0.0.0', port), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def next(self):
        if self.studio.camera_stop.is_set(): raise ValueError('Station camera stopped; reconnect in Studio')
        with self.lock:
            # Single outstanding, one-use, short-lived challenge. Issue time is
            # earlier than exposure and must be AFTER each completed belt move.
            self.pending = (secrets.token_hex(16), time.monotonic())
            return {'challenge': self.pending[0]}

    def receive(self, payload):
        with self.lock:
            challenge = self.pending
            self.pending = None
        if self.studio.camera_stop.is_set(): raise ValueError('Station camera stopped')
        if not challenge or payload.get('challenge') != challenge[0] or time.monotonic() - challenge[1] > 3:
            raise ValueError('Expired or reused frame request; request a new frame')
        raw = base64.b64decode(payload['image_base64'].split(',')[-1], validate=True)
        if not raw.startswith(b'\xff\xd8'): raise ValueError('JPEG required')
        with Image.open(io.BytesIO(raw)) as opened:
            if opened.width * opened.height > 2_000_000: raise ValueError('Preview exceeds 2 megapixels')
            image = ImageOps.exif_transpose(opened).convert('RGB')
        identity = str(payload.get('camera_id', ''))
        if not identity or len(identity) > 200: raise ValueError('Camera identity required')
        with self.lock:
            # Compare stream geometry only: the WebView device id can change after an app update.
            if self.identity is not None and stream_key(identity) != stream_key(self.identity):
                raise ValueError('Phone stream resolution changed; reconnect and recalibrate')
            if self.latest and image.size != self.latest[0].size:
                raise ValueError('Phone resolution changed; reconnect and recalibrate')
            self.identity = identity
            self.latest = (image, challenge[1], time.monotonic())
        return {'accepted': True}

    def close(self):
        self.token = secrets.token_urlsafe(24)
        self.server.shutdown()
        self.server.server_close()
