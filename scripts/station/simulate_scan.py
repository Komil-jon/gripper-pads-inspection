"""Exercise the scan plan with synthetic profiles; never connects to hardware."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station.acquisition import simulate_scan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New run directory")
    args = parser.parse_args()
    manifest = simulate_scan(json.loads(args.plan.read_text()), args.output)
    print(f"SIMULATED: {manifest['profile_count']} profiles; files saved in {args.output}")


if __name__ == "__main__":
    main()
