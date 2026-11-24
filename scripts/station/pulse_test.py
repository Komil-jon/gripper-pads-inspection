"""Emit one exact, bounded pulse count for belt-scale (pulses/mm) calibration.

The ordinary move tool converts millimetres to pulses and so needs a measured
scale first. This commissioning tool instead sends a raw pulse count through the
existing SerialConveyor protocol (ACK/DONE, heartbeat, STOP on Ctrl-C), and
appends what was emitted to a CSV log. The operator then measures the actual
travel independently (ruler/scale against a mark on the belt AND on a specimen)
and types it into the log's ``actual_mm`` column. Nothing is calibrated
automatically and no millimetre value is inferred from pulses.

Without --execute it only previews the command.
"""
import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

FIELDS = ['logged_at_utc', 'role', 'pulses', 'rate_pulses_s', 'acceleration_pulses_s2', 'result',
          'actual_mm', 'measured_on', 'instrument', 'notes']


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--pulses', type=int, required=True)
    parser.add_argument('--rate', type=int, default=200, help='Peak pulse rate (pulses/s); default 200')
    parser.add_argument('--accel', type=int, default=400, help='Ramp (pulses/s^2); default 400')
    parser.add_argument('--max-pulses', type=int, default=20000, help='Safety cap for this bench; default 20000')
    parser.add_argument('--role', choices=['fit', 'validation', 'direction_check'], required=True)
    parser.add_argument('--log', type=Path, default=ROOT / 'outputs/station/belt_scale_log.csv')
    parser.add_argument('--port', help='Arduino serial port (only with --execute)')
    parser.add_argument('--execute', action='store_true', help='Actually send the pulses')
    args = parser.parse_args()
    if not 1 <= args.pulses <= min(args.max_pulses, 1000000):
        parser.error(f'--pulses must be 1..{args.max_pulses}')
    if not 1 <= args.rate <= 2000 or not 1 <= args.accel <= 20000:
        parser.error('rate must be 1..2000 and accel 1..20000 (firmware limits)')
    spec = {'pulses': args.pulses, 'rate_pulses_s': args.rate, 'acceleration_pulses_s2': args.accel}
    print(f'{args.role}: {args.pulses} pulses at up to {args.rate} pulses/s (ramp {args.accel} pulses/s^2)')
    if not args.execute:
        print('Preview only: no serial port opened. Add --execute --port <port> to move the belt.')
        return
    if not args.port:
        parser.error('--execute needs --port')
    from gripper_station.conveyor import SerialConveyor
    try:
        with SerialConveyor(args.port) as conveyor:
            result = conveyor.move(spec)
        outcome = f"DONE {result['pulses_emitted']}"
    except (KeyboardInterrupt, Exception) as error:  # keep failed attempts in the log
        outcome = f'FAILED {type(error).__name__}: {error}'
    args.log.parent.mkdir(parents=True, exist_ok=True)
    new = not args.log.exists()
    with args.log.open('a', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        if new:
            writer.writeheader()
        writer.writerow({'logged_at_utc': datetime.now(timezone.utc).isoformat(), 'role': args.role, **spec,
                         'result': outcome, 'actual_mm': '', 'measured_on': '', 'instrument': '', 'notes': ''})
    print(outcome)
    print(f'Logged to {args.log}. Measure the travel independently and fill actual_mm/measured_on/instrument.')


if __name__ == '__main__':
    main()
