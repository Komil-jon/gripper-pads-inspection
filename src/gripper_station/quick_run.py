"""Quick positioning trials: place a pad, Studio detects it, moves it to the line and
records the trial itself.

run_once  Capture & hold -> start trial (baseline frame saved) -> Position at line ->
          record the trial with Studio's signed camera stop error. Failures are recorded
          too. The single detection is assumed to be the placed pad (saved frames allow
          a later check); counts are therefore "auto-matched", not reviewed.
Auto      A watcher arms on an empty belt (remembering any fixed boxes on station parts
          as background), then starts run_once when exactly one new pad has stayed
          still for a few checks. After a run it waits for the belt to be cleared.
Stats     Camera stop error (bias, MAE, RMSE, SD, max), motion success and detection
          counts for the current quick session.
"""
from datetime import datetime, timezone
import math
import statistics
import threading
import time

AUTO = {'period_s': 0.5, 'still_checks': 4, 'still_px': 6.0, 'empty_checks': 2, 'background_iou': 0.5}


def _q(studio):
    return studio.state.setdefault('quick', {'auto': False, 'phase': 'idle', 'message': '', 'last': None,
                                             'stats': None, 'session': None, 'specimen': 'pad'})


def _set(studio, **values):
    with studio.lock:
        _q(studio).update(values)


def session_id():
    return 'quick-' + datetime.now().strftime('%Y%m%d')


def _check_ready(studio):
    if studio.state['mode'] != 'hardware' or studio.conveyor is None:
        raise ValueError('Connect the Arduino (Setup step 2)')
    config = studio.config
    if not (config['camera'].get('calibrated') and config['conveyor'].get('calibrated')):
        raise ValueError('Calibrate camera and belt first (Setup step 3)')
    if not config.get('positioning', {}).get('stop_line'):
        raise ValueError('Set the stop line first (Setup step 5)')
    if not studio.state['camera'].get('connected'):
        raise ValueError('Connect the camera (Setup step 1)')


def run_once(studio, specimen=None, notes=''):
    """One complete trial. Never leaves a half-recorded trial behind."""
    from .evaluation import begin_trial, record_trial
    _check_ready(studio)
    q = _q(studio)
    specimen = (specimen or q.get('specimen') or 'pad').strip()[:100] or 'pad'
    session = q.get('session') or session_id()
    _set(studio, phase='running', message=f'Detecting {specimen}', session=session, specimen=specimen)
    started = time.monotonic()
    with studio.lock:
        studio.state['positioning'] = {}  # nothing from the previous trial
    image = studio._capture_for_position(time.monotonic())
    captured = time.monotonic()
    studio.inspect(image, 'camera_capture')
    inspected = time.monotonic()
    detected = len(studio.record['objects']) if studio.record else 0
    bring_in = bring_into_view(studio, specimen) if detected == 1 and not studio.plan else []
    if bring_in:
        detected = len(studio.record['objects']) if studio.record else 0
        inspected = time.monotonic()
    first = (studio.plan or {}).get('geometry') or {}
    detection = {'scores': [o.get('detection_score') for o in (studio.record or {}).get('objects', [])],
                 'pad_length_along_belt_mm': first.get('length_along_belt_mm'),
                 'start_gap_mm': ((studio.plan or {}).get('positioning') or {}).get('gap_to_target_mm')}
    begin_trial(studio)
    outcome, problem = 'not_attempted', ''
    if detected == 1 and not studio.plan:
        problem = 'move refused before starting: ' + str(studio.state.get('plan_error') or 'no plan')
    elif detected == 1:
        _set(studio, message=f'Moving {specimen} to the line')
        try:
            studio.position()
            outcome = 'success' if studio.state['positioning'].get('status') == 'at_line' else 'failed'
            if studio.cancel.is_set():
                outcome, problem = 'failed', 'stopped by operator'
        except Exception as error:  # keep the failure as data
            outcome, problem = 'failed', str(error)
    else:
        problem = 'no pad detected' if detected == 0 else f'{detected} detections; one pad expected'
    finished = time.monotonic()
    timing = {'capture_s': captured - started, 'detection_s': inspected - captured,
              'positioning_s': finished - inspected, 'total_s': finished - started}
    row = record_trial(studio, {'timing': timing, 'detection': detection, 'bring_in': bring_in,
        'session': session, 'specimen': specimen, 'expected': 1, 'true_positive': min(1, detected),
        'surface_review': 'not_reviewed', 'condition': 'unknown', 'motion_outcome': outcome,
        'notes': ('auto quick run; detection auto-matched (not reviewed)' + (f'; {problem}' if problem else '') +
                  (f'; {notes}' if notes else ''))[:2000]})
    camera_error = (row.get('camera_positioning') or {}).get('camera_stop_error_mm')
    last = {'trial_id': row['trial_id'], 'specimen': specimen, 'detected': detected, 'motion': outcome,
            'camera_stop_error_mm': camera_error, 'problem': problem,
            'at': datetime.now(timezone.utc).isoformat()}
    message = (f'{specimen}: stopped {camera_error:+.2f} mm from target (camera)' if outcome == 'success' and camera_error is not None
               else f'{specimen}: {outcome.replace("_", " ")}' + (f' - {problem}' if problem else ''))
    _set(studio, phase='done', last=last, message=message, stats=stats(studio, session))
    return last


OUT_OF_VIEW = ('outside the validated camera ROI', 'touches image border')


def bring_into_view(studio, specimen, step_mm=15.0, max_moves=4):
    """A pad seen but partly outside the usable view is moved in before the run:
    forward when it is before the stop line, in reverse when it is past it (if the
    firmware can reverse). Each move is logged; gives up after max_moves."""
    from .calibration import project
    log = []
    for attempt in range(max_moves):
        error = str(studio.state.get('plan_error') or '')
        if studio.plan or not studio.record or len(studio.record['objects']) != 1 or not any(k in error for k in OUT_OF_VIEW):
            break
        camera, stop = studio.config['camera'], studio.config['positioning']['stop_line']
        box = studio.record['objects'][0]['detection_bbox_xyxy_px']
        centre_s = project([[(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]], camera['homography_px_to_st_mm'])[0][0]
        direction = 'forward' if centre_s < stop['s_mm'] else 'reverse'
        if direction == 'reverse' and not getattr(studio.conveyor, 'can_reverse', False):
            break
        _set(studio, message=f'Bringing {specimen} into view ({direction}, move {attempt + 1})')
        spec = studio.make_move(step_mm, studio.config['conveyor']['position_speed_mm_s'])
        if direction == 'reverse':
            spec = {**spec, 'direction': 'reverse'}
        studio.move(spec)
        studio.cancel.wait(studio.config.get('positioning', {}).get('settle_time_s', .15))
        studio.inspect(studio._capture_for_position(time.monotonic()), 'camera_capture')
        log.append({'move': attempt + 1, 'direction': direction, 'commanded_mm': spec['distance_mm'],
                    'reason': error[:120], 'in_view_after': bool(studio.plan)})
    return log


def stats(studio, session):
    from .evaluation import trials
    rows = [r for r in trials(studio) if r['session'] == session]
    errors = [(r.get('camera_positioning') or {}).get('camera_stop_error_mm') for r in rows
              if r['motion_outcome'] == 'success']
    errors = [e for e in errors if isinstance(e, (int, float)) and math.isfinite(e)]
    attempts = [r for r in rows if r['motion_outcome'] != 'not_attempted']
    out = {'session': session, 'trials': len(rows), 'motion_attempts': len(attempts),
           'motion_successes': sum(r['motion_outcome'] == 'success' for r in attempts),
           'detection_misses': sum(r['fn'] for r in rows), 'extra_detections': sum(r['fp'] for r in rows), 'n': len(errors)}
    if errors:
        out.update(bias_mm=statistics.mean(errors), mae_mm=statistics.mean(abs(e) for e in errors),
                   rmse_mm=math.sqrt(statistics.mean(e * e for e in errors)),
                   sd_mm=statistics.stdev(errors) if len(errors) > 1 else None,
                   max_abs_mm=max(abs(e) for e in errors))
    return out


# ---------------------------------------------------------------------------
# Auto-start
# ---------------------------------------------------------------------------
def _iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def detect_boxes(studio):
    """Detector-only boxes on the latest frame (no state change)."""
    with studio.camera_lock:
        image = getattr(studio, 'camera_frame', None)
        image = image.copy() if image is not None else None
    if image is None:
        return None
    with studio.model_lock:
        pipeline = studio.get_pipeline()
        inspector = pipeline.inspector
        result = inspector.detector.predict(source=image.convert('RGB'), conf=pipeline.conf, imgsz=inspector.imgsz,
                                            device=str(pipeline.device), verbose=False, max_det=20)[0]
    return [[float(v) for v in box] for box in result.boxes.xyxy.cpu().numpy()]


class AutoStarter:
    """Arms on an empty belt, starts a run for one still, new pad, then waits for clearing."""

    def __init__(self, studio, detector=None, starter=None, options=None):
        self.studio, self.options = studio, {**AUTO, **(options or {})}
        self.detector = detector or (lambda: detect_boxes(studio))
        self.starter = starter or (lambda: studio.submit('quick_run', lambda: run_once(studio)))
        self.stop_event = threading.Event()
        self.background, self.track, self.empty, self.state = None, [], 0, 'waiting_for_clear'
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self.loop, daemon=True, name='quick-auto')
        self.thread.start()

    def stop(self):
        self.stop_event.set()

    def loop(self):
        while not self.stop_event.wait(self.options['period_s']):
            try:
                self.step()
            except Exception as error:
                _set(self.studio, message=f'Auto-start paused: {error}')

    def step(self):
        studio = self.studio
        if studio.state['busy']:
            return
        boxes = self.detector()
        if boxes is None:
            return
        if self.background is None:
            # Taken when auto-start is switched on with the belt empty: anything detected
            # now is fixed station hardware and is ignored from then on.
            self.background = list(boxes)
        new = [b for b in boxes if not any(_iou(b, g) >= self.options['background_iou'] for g in self.background)]
        if self.state == 'waiting_for_clear':
            self.empty = self.empty + 1 if not new else 0
            if self.empty >= self.options['empty_checks']:
                self.state, self.track = 'armed', []
                _set(studio, phase='armed', message='Ready: place one pad on the belt (hands clear once it is down)')
            else:
                _set(studio, phase='waiting_for_clear', message='Clear the belt (remove the last pad) to arm auto-start')
            return
        if len(new) != 1:
            self.track = []
            if len(new) > 1:
                _set(studio, message='More than one pad seen: place one pad at a time')
            return
        centre = ((new[0][0] + new[0][2]) / 2, (new[0][1] + new[0][3]) / 2)
        if self.track and math.dist(centre, self.track[-1]) > self.options['still_px']:
            self.track = []
        self.track.append(centre)
        remaining = self.options['still_checks'] - len(self.track)
        if remaining > 0:
            _set(studio, phase='armed', message=f'Pad seen - starting when it is still ({remaining})')
            return
        self.state, self.track, self.empty = 'waiting_for_clear', [], 0
        _set(studio, phase='starting', message='Starting run')
        self.starter()


def set_auto(studio, enabled, specimen=None):
    current = getattr(studio, 'quick_auto', None)
    if specimen is not None:
        _set(studio, specimen=str(specimen).strip()[:100] or 'pad')
    if not enabled:
        if current:
            current.stop()
        studio.quick_auto = None
        _set(studio, auto=False, phase='idle', message='Auto-start off')
        return
    _check_ready(studio)
    if current:
        return
    studio.quick_auto = AutoStarter(studio)
    _set(studio, auto=True, session=_q(studio).get('session') or session_id(),
         message='Auto-start on (belt must be empty now: fixed parts seen now are ignored)')
    studio.quick_auto.start()
