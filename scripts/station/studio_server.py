"""Run the local inspection studio: camera, vision, conveyor, scan data and results."""
import argparse
import signal
from pathlib import Path
import sys
import threading
import webbrowser

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station.studio import Studio
from gripper_station.httpd import create_server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8771)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/studio")
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    studio = Studio(args.config, args.output)
    server = create_server(studio, args.port)
    def stop(*_):
        threading.Thread(target=server.shutdown, daemon=True).start()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"Gripper Inspection Studio: {url}", flush=True)
    print("Local control only. Starts in simulation; no device is opened until requested.", flush=True)
    from gripper_station.phone import lan_addresses
    addresses = lan_addresses()
    print(f"Phone camera: use the Gripper Field Test app (0.5.1). In Studio choose Control -> Device connections -> "
          f"Mobile camera · Wi-Fi -> Connect camera; the app's server address"
          f"{' will be http://' + addresses[0] + ':8772' if addresses else ''} and token are then printed here.", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        studio.close()


if __name__ == "__main__":
    main()
