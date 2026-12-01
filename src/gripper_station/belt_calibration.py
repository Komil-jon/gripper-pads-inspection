"""Camera-measured belt scale (pulses per mm) and operator ruler checks, run from Studio.

Measure: with the checkerboard lying on the belt and the camera already calibrated,
Studio sends known pulse counts and measures each travel from the mean position of
all board corners in a fresh frame taken after the move. Pulses/mm = total pulses /
total measured mm (Studio's convention). The board moves forward only, so when the
next move would carry it out of view the run pauses and asks for it to be moved
back; the collected runs are kept and Continue resumes.

Ruler check: Studio moves a pad a set distance with the fitted scale and the operator
types the travel measured independently with a ruler; the error is recorded. These
checks are the independent validation of the camera-measured scale.
"""
import math
import statistics
import time
from copy import deepcopy
from datetime import datetime, timezone

import numpy as np

from .calibration import project, rotate_mapping, same_phone_stream, stop_line_from_marks
from .checkerboard import board_s, detect_board

DEFAULT = {'inner': (9, 7), 'square_mm': 18.0, 'probe_pulses': 400, 'fit_mm': (10, 20, 30), 'repeats': 3,
           'rate': 200, 'accel': 400, 'settle_s': 0.5, 'max_pulses': 20000}


MAX_FIRMWARE_RATE = 2000  # pulses/s, conveyor.ino limit
MAX_POSITION_SPEED = 10.0  # mm/s, the positioning speed in the report (Figure 4)


def fit_speed_limits(conveyor, scan=None):
    """Keep speeds within the report's 10 mm/s and 80% of the firmware pulse-rate limit for this scale."""
    limit = min(MAX_POSITION_SPEED, math.floor(0.8 * MAX_FIRMWARE_RATE / conveyor['pulses_per_mm'] * 100) / 100)
    changed = {}
    if conveyor.get('position_speed_mm_s', 0) > limit:
        changed['position_speed_mm_s'] = conveyor['position_speed_mm_s'] = limit
    if scan is not None and scan.get('speed_mm_s', 0) > limit:
        changed['scan_speed_mm_s'] = scan['speed_mm_s'] = limit
    return changed


def empty_state():
    return {'status': 'not_started', 'message': '', 'probe': None, 'samples': [], 'queue': [],
            'pulses_per_mm': None, 'summary': None}


def _state(studio):
    return studio.state.setdefault('belt_calibration', empty_state())


def _set(studio, **values):
    with studio.lock:
        _state(studio).update(values)


def _bgr(image):
    return np.asarray(image.convert('RGB'))[:, :, ::-1].copy()


def _check_ready(studio):
    if studio.state['mode'] != 'hardware' or studio.conveyor is None:
        raise ValueError('Choose Hardware mode and connect the Arduino in Studio first')
    camera = studio.config['camera']
    if camera.get('calibrated') is not True:
        raise ValueError('Calibrate the camera first (Auto-calibrate camera)')
    if studio.phone and not same_phone_stream(camera.get('input_source'), studio.state['camera'].get('camera_id')):
        raise ValueError('The phone stream resolution differs from the calibrated one; recalibrate the camera first')
    if not studio.state['camera'].get('connected'):
        raise ValueError('Connect the camera and keep it streaming')


def pulse_move(studio, pulses, rate=DEFAULT['rate'], accel=DEFAULT['accel'], direction='forward'):
    """Send an exact pulse count (no mm conversion), with Studio's stop and fault handling."""
    if type(pulses) is not int or not 1 <= pulses <= DEFAULT['max_pulses']:
        raise ValueError(f'Pulse count must be 1..{DEFAULT["max_pulses"]}')
    peak = min(rate, math.sqrt(pulses * accel))
    spec = {'pulses': pulses, 'rate_pulses_s': int(rate), 'acceleration_pulses_s2': int(accel),
            'ideal_duration_s': pulses / peak + peak / accel, 'purpose': 'belt_calibration'}
    if direction == 'reverse':
        spec['direction'] = 'reverse'
    studio.invalidate_plan()
    with studio.lock:
        studio.state['conveyor']['last_move'] = spec
        studio.state['camera']['live_detection'] = False
    try:
        receipt = studio.conveyor.move(spec, stop_event=studio.cancel, on_progress=studio._progress)
    except Exception:
        studio.conveyor.close()
        studio.conveyor = None
        with studio.lock:
            studio.state['conveyor'].update(position_mm=None, position_known=False, connected=False, port=None)
        raise
    with studio.lock:
        studio.state['conveyor']['last_receipt'] = receipt
    return receipt


def board_position(studio, settle_s, inner):
    """Board s (mm) and the s still visible beyond the board, from a fresh frame."""
    after = time.monotonic()
    studio.cancel.wait(settle_s)
    image = studio._capture_for_position(after)
    bgr = _bgr(image)
    grid = detect_board(bgr, inner)
    if grid is None:
        return None
    homography = studio.config['camera']['homography_px_to_st_mm']
    s_corners = project(grid.reshape(-1, 2), homography)[:, 0]
    centre_x = float(grid[..., 0].mean())
    height = bgr.shape[0]
    edge = project(np.array([[centre_x, 0.0], [centre_x, height - 1.0]]), homography)[:, 0]
    view_end = float(edge.max())
    st = project(grid.reshape(-1, 2), homography)
    return {'s_mm': board_s(grid, homography), 't_mm': float(st[:, 1].mean()),
            'board_lead_mm': float(s_corners.max()), 'view_end_mm': view_end}


def measure(studio, options=None):
    """Run (or continue) the camera-measured belt calibration."""
    o = {**DEFAULT, **(options or {})}
    _check_ready(studio)
    state = _state(studio)
    if state['status'] in ('not_started', 'done', 'failed'):
        with studio.lock:
            studio.state['belt_calibration'] = empty_state()
            state = studio.state['belt_calibration']
            state['started_at'] = datetime.now(timezone.utc).isoformat()
    margin = o['square_mm'] * 1.5  # board edge lies one square beyond the outer corners

    def where(label):
        position = board_position(studio, o['settle_s'], o['inner'])
        if position is None:
            raise ValueError(f'Checkerboard not visible ({label}). Put it flat on the belt near the start of the view and press Continue')
        return position

    def room(position, mm):
        return position['board_lead_mm'] + margin + mm < position['view_end_mm']

    def pause(message):
        _set(studio, status='needs_reposition', message=message)

    _set(studio, status='running', message='Measuring')
    if state['probe'] is None:
        start = where('before the first move')
        _set(studio, start_s_mm=start['s_mm'])
        pulse_move(studio, o['probe_pulses'], o['rate'], o['accel'])
        end = where('after the first move')
        travel = end['s_mm'] - start['s_mm']
        if travel <= 0.5:
            _set(studio, status='failed', message=f'Board moved {travel:.2f} mm for {o["probe_pulses"]} pulses. '
                 'Check belt direction (s must increase along travel), motor power and that the board is fixed to the belt.')
            raise ValueError(_state(studio)['message'])
        rough = o['probe_pulses'] / travel
        queue = [{'target_mm': mm, 'pulses': max(1, round(mm * rough))} for mm in o['fit_mm'] for _ in range(o['repeats'])]
        _set(studio, probe={'pulses': o['probe_pulses'], 'camera_mm': travel, 'rough_pulses_per_mm': rough}, queue=queue)
    while _state(studio)['queue']:
        if studio.cancel.is_set():
            pause('Stopped. Press Continue to resume the remaining moves.')
            return
        step = _state(studio)['queue'][0]
        before = where('before a move')
        if not room(before, step['target_mm']) and getattr(studio.conveyor, 'can_reverse', False):
            # Bring the board back by itself instead of asking for it to be moved.
            before = return_board(studio, before, o, where)
        if not room(before, step['target_mm']):
            pause(f'The board is near the end of the view. Slide it back to the start of the view (keep it flat, '
                  f'fixed to the belt), then press Continue. {len(_state(studio)["samples"])} of '
                  f'{len(_state(studio)["samples"]) + len(_state(studio)["queue"])} moves done.')
            return
        pulse_move(studio, step['pulses'], o['rate'], o['accel'])
        after = where('after a move')
        with studio.lock:
            state = _state(studio)
            ds, dt = after['s_mm'] - before['s_mm'], after['t_mm'] - before['t_mm']
            # Travel is the full displacement: the belt may run at an angle to the
            # paper's s axis (paper or camera not square to the belt).
            state['samples'].append({'pulses': step['pulses'], 'camera_mm': math.hypot(ds, dt), 'camera_ds_mm': ds,
                                     'camera_dt_mm': dt, 'target_mm': step['target_mm']})
            state['queue'] = state['queue'][1:]
            state['message'] = f'{len(state["samples"])} moves measured'
    samples = _state(studio)['samples']
    if any(s.get('camera_ds_mm', s['camera_mm']) <= 0 for s in samples):
        _set(studio, status='failed', message='A measured move was not forward; check that the board is fixed to the belt and nothing slipped')
        raise ValueError(_state(studio)['message'])
    ppm = sum(s['pulses'] for s in samples) / sum(s['camera_mm'] for s in samples)
    per_run = [s['camera_mm'] / s['pulses'] * ppm for s in samples]  # each run's own scale relative to the fit
    residuals = [s['camera_mm'] - s['pulses'] / ppm for s in samples]
    summary = {'pulses_per_mm': ppm, 'runs': len(samples),
               'residual_max_mm': max(abs(r) for r in residuals),
               'residual_rms_mm': math.sqrt(sum(r * r for r in residuals) / len(residuals)),
               'run_scale_sd_percent': 100 * statistics.stdev(per_run) if len(per_run) > 1 else None,
               'travel_mm_total': sum(s['camera_mm'] for s in samples),
               'square_mm_used': studio.config['camera'].get('auto_calibration', {}).get('square_mm_used'),
               'method': 'camera-measured checkerboard travel; validate with ruler checks',
               'measured_at': datetime.now(timezone.utc).isoformat()}
    config = deepcopy(studio.config)
    alignment = align_to_travel(config, samples)
    summary['travel_alignment'] = alignment
    config['conveyor'].update(calibrated=True, pulses_per_mm=ppm,
                              calibration_samples=[{'pulses': s['pulses'], 'actual_mm': round(s['camera_mm'], 4),
                                                    'measured_by': 'camera_checkerboard'} for s in samples],
                              auto_calibration=summary, ruler_checks=[])
    summary['speed_limits_applied'] = fit_speed_limits(config['conveyor'], config.get('scan'))
    studio.update_config(config, from_operation=True)
    append_history(studio, 'belt', {**summary, 'samples': deepcopy(samples), 'board_returns': deepcopy(_state(studio).get('returns', [])),
                                    'homography_px_to_st_mm_after': config['camera']['homography_px_to_st_mm']})
    _set(studio, status='done', pulses_per_mm=ppm, summary=summary,
         message=f'{ppm:.3f} pulses/mm from {len(samples)} camera-measured moves. Now do 2-3 ruler checks.')
    studio.event('Belt calibrated', f'{ppm:.3f} pulses/mm; fit residual max {summary["residual_max_mm"]:.3f} mm; '
                 f'belt travel was {alignment["measured_deg"]:+.2f} deg from the paper axis (corrected)', 'success')


MAX_TRAVEL_ANGLE_DEG = 20


def align_to_travel(config, samples):
    """Rotate the camera mapping so +s is the belt's measured travel direction.

    The paper defines the camera's s axis; if the paper (or the camera) is not square to
    the belt, the board's measured motion has a sideways component. The direction of the
    summed motion is the belt's true travel direction in the old coordinates; rotating the
    mapping by it makes s exactly along travel, whatever the paper and camera angles. A
    stop line already marked is recomputed from its saved image points.
    """
    ds = sum(s.get('camera_ds_mm', s['camera_mm']) for s in samples)
    dt = sum(s.get('camera_dt_mm', 0.0) for s in samples)
    angle = math.atan2(dt, ds)
    if abs(math.degrees(angle)) > MAX_TRAVEL_ANGLE_DEG:
        raise ValueError(f'The board moved {math.degrees(angle):.1f} deg sideways relative to the paper axis. '
                         'Check that the board is fixed to the belt and roughly square to it, then measure again')
    camera = config['camera']
    previous = camera.get('travel_alignment', {})
    camera['homography_px_to_st_mm'] = rotate_mapping(camera['homography_px_to_st_mm'], angle).tolist()
    result = {'measured_deg': math.degrees(angle), 'total_rotation_deg': previous.get('total_rotation_deg', 0.0) + math.degrees(angle),
              'sideways_mm_per_100mm': 100 * math.tan(angle), 'samples': len(samples),
              'method': 'direction of the summed checkerboard displacement during belt calibration',
              'measured_at': datetime.now(timezone.utc).isoformat()}
    camera['travel_alignment'] = result
    stop = (config.get('positioning') or {}).get('stop_line')
    if stop:
        config['positioning']['stop_line'] = {**stop_line_from_marks(stop['points_xy_px'], camera, stop['clearance_mm'],
                                                                    stop['tolerance_mm']), 'calibrated': stop.get('calibrated', False)}
    return result


def append_history(studio, kind, entry):
    """Every calibration is kept (outputs/studio/calibration_history.jsonl) for repeatability."""
    import json
    line = {'kind': kind, 'recorded_at': datetime.now(timezone.utc).isoformat(), **entry}
    with (studio.output / 'calibration_history.jsonl').open('a') as stream:
        stream.write(json.dumps(line, default=str) + '\n')


def return_board(studio, position, o, where):
    """Reverse the belt to carry the board back to where the run started, then take up
    the belt slack with a short forward move that is not measured. Returns the board
    position after the take-up (the next measured move starts from there)."""
    rough = (_state(studio).get('probe') or {}).get('rough_pulses_per_mm') or studio.config['conveyor']['pulses_per_mm']
    start = _state(studio).get('start_s_mm')
    back_mm = position['s_mm'] - (start if start is not None else position['s_mm'] - 60)
    takeup = max(1, round(3 * rough))  # 3 mm forward
    pulses = round((back_mm + 3) * rough)
    _set(studio, message=f'Board near the end of the view: reversing {back_mm:.0f} mm to the start')
    while pulses > 0:
        chunk = min(pulses, DEFAULT['max_pulses'])
        pulse_move(studio, chunk, o['rate'], o['accel'], direction='reverse')
        pulses -= chunk
    pulse_move(studio, takeup, o['rate'], o['accel'])  # slack taken up in the forward direction
    after = where('after reversing the board back')
    with studio.lock:
        _state(studio).setdefault('returns', []).append(
            {'from_s_mm': position['s_mm'], 'to_s_mm': after['s_mm'], 'reversed_mm_estimate': back_mm + 3,
             'takeup_pulses': takeup, 'at': datetime.now(timezone.utc).isoformat()})
    studio.event('Board returned', f'Reversed about {back_mm + 3:.0f} mm and took up the slack; calibration continues')
    return after


def ruler_move(studio, distance_mm):
    """Move a set distance with the fitted scale so the operator can measure it independently."""
    if studio.state['mode'] != 'hardware' or studio.conveyor is None:
        raise ValueError('Choose Hardware mode and connect the Arduino first')
    belt = studio.config['conveyor']
    if belt.get('calibrated') is not True:
        raise ValueError('Measure the belt scale first')
    distance = float(distance_mm)
    if not 5 <= distance <= min(200, belt.get('max_cycle_travel_mm', 200)):
        raise ValueError('Choose a ruler-check distance between 5 and 200 mm')
    pulses = round(distance * belt['pulses_per_mm'])
    pulse_move(studio, pulses)
    with studio.lock:
        studio.state['belt_ruler_pending'] = {'pulses': pulses, 'predicted_mm': pulses / belt['pulses_per_mm'],
                                              'pulses_per_mm': belt['pulses_per_mm']}


def ruler_record(studio, measured_mm):
    pending = studio.state.get('belt_ruler_pending')
    if not pending:
        raise ValueError('Press "Move for ruler check" first, then type the distance you measured')
    measured = float(measured_mm)
    if not 0 < measured < 1000:
        raise ValueError('Type the measured travel in mm')
    error = measured - pending['predicted_mm']
    check = {**pending, 'measured_mm': measured, 'error_mm': error, 'error_percent': 100 * error / pending['predicted_mm'],
             'recorded_at': datetime.now(timezone.utc).isoformat(), 'method': 'operator ruler, pad on belt'}
    config = deepcopy(studio.config)
    config['conveyor'].setdefault('ruler_checks', []).append(check)
    studio.update_config(config)
    append_history(studio, 'ruler_check', check)
    with studio.lock:
        studio.state['belt_ruler_pending'] = None
    return ruler_summary(config['conveyor'])


def ruler_summary(belt):
    checks = [c for c in belt.get('ruler_checks', []) if c.get('pulses_per_mm') == belt.get('pulses_per_mm')]
    if not checks:
        return {'n': 0}
    errors = [c['error_mm'] for c in checks]
    return {'n': len(checks), 'mean_error_mm': statistics.mean(errors), 'max_abs_error_mm': max(map(abs, errors)),
            'mean_error_percent': statistics.mean(c['error_percent'] for c in checks)}
