"""Run the local inspection studio: camera, vision, conveyor, scan data and results."""
import argparse
import logging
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
    args.output.mkdir(parents=True, exist_ok=True)
    # Everything that goes wrong is kept in outputs/studio/studio.log (and printed).
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.FileHandler(args.output / "studio.log"), logging.StreamHandler()])
    log = logging.getLogger("gripper_studio")
    threading.excepthook = lambda a: log.error("Thread %s crashed", a.thread.name if a.thread else "?",
                                               exc_info=(a.exc_type, a.exc_value, a.exc_traceback))
    log.info("Studio starting on port %s", args.port)
    studio = Studio(args.config, args.output)
    server = create_server(studio, args.port)
    def stop(*_):
        threading.Thread(target=server.shutdown, daemon=True).start()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"Gripper Inspection Studio: {url}", flush=True)
    print("Local control only. Starts in simulation; no device is opened until requested.", flush=True)
    from gripper_station.phone import lan_addresses, setup_text
    print(setup_text(8772, studio.phone_token, lan_addresses()), flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        studio.close()


if __name__ == "__main__":
    main()
