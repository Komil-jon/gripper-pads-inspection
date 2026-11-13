"""Preview, or explicitly execute, one calibrated bounded conveyor move."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station.planning import move_spec, positive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--distance-mm", type=float, required=True)
    parser.add_argument("--speed-mm-s", type=float, required=True)
    parser.add_argument("--port", help="Arduino serial port; used only with --execute")
    parser.add_argument("--execute", action="store_true", help="Send this one move to hardware")
    args = parser.parse_args()
    belt = json.loads(args.config.read_text())["conveyor"]
    try:
        move = move_spec(args.distance_mm, args.speed_mm_s, belt["acceleration_mm_s2"], belt["pulses_per_mm"])
        if move["distance_mm"] > positive(belt["max_cycle_travel_mm"], "travel limit"):
            raise ValueError("Requested move exceeds the configured travel limit")
        if move["speed_mm_s"] > positive(belt["position_speed_mm_s"], "speed limit"):
            raise ValueError("Requested move exceeds the configured positioning speed")
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(move, indent=2))
    if not args.execute:
        print("Preview only: no serial port opened")
        return
    if belt.get("calibrated") is not True or not args.port:
        parser.error("Execution needs measured belt calibration (calibrated=true) and --port")
    from gripper_station.conveyor import SerialConveyor
    with SerialConveyor(args.port) as conveyor:
        print(json.dumps(conveyor.move(move), indent=2))


if __name__ == "__main__":
    main()
