"""Operator-reviewed trial counts and independent displacement measurements."""
import csv
import io
import json
import math
import secrets
from copy import deepcopy
from collections import defaultdict
from pathlib import Path
import numpy as np


def number(value):
    if value in (None, ''): return None
    value = float(value)
    if not math.isfinite(value): raise ValueError('Measurement must be finite')
    return value


def begin_trial(studio):
    pending = studio.output / 'trial-pending.json'
    if pending.exists(): raise ValueError('Record the current trial before starting another')
    inspection = deepcopy(studio.state['inspection'])
    if not inspection or inspection['source'] != 'camera_capture':
        raise ValueError('Capture & hold the initial placement before starting a trial')
    for old in trials(studio):
        if old['inspection_id'] == inspection['id']:
            raise ValueError('Capture a new placement; this frame is already recorded')
    studio.save_observation()
    from .studio import write_json
    write_json(pending, {'inspection': inspection, 'record': deepcopy(studio.record),
        'config': deepcopy(studio.config), 'mode': studio.state['mode'],
        'run_id': studio.state['run_id']})


def record_trial(studio, payload):
    session = str(payload.get('session', '')).strip()
    specimen = str(payload.get('specimen', '')).strip()
    if not session or not specimen or max(len(session), len(specimen)) > 100:
        raise ValueError('Enter session and specimen IDs (maximum 100 characters)')
    pending_path = studio.output / 'trial-pending.json'
    baseline = json.loads(pending_path.read_text()) if pending_path.exists() else None
    inspection = baseline['inspection'] if baseline else studio.state['inspection']
    if not inspection or inspection['source'] not in ('camera_capture', 'uploaded_photo'):
        raise ValueError('Capture & hold a frame before recording this trial')
    expected, tp = payload.get('expected'), payload.get('true_positive')
    predicted = len(inspection['objects'])
    if type(expected) is not int or type(tp) is not int or not 0 <= tp <= min(expected, predicted) or expected > 100:
        raise ValueError('Matched detections must be between zero and both the expected and detected counts')
    review = payload.get('surface_review', 'not_reviewed')
    condition = payload.get('condition', 'unknown')
    if condition not in ('unknown', 'intact', 'damaged'):
        raise ValueError('Invalid specimen condition')
    outcome = payload.get('motion_outcome', 'not_attempted')
    if review not in ('correct', 'incorrect', 'not_reviewed') or outcome not in ('success', 'failed', 'not_attempted'):
        raise ValueError('Invalid review outcome')
    if outcome != 'not_attempted' and baseline is None:
        raise ValueError('Start trial from the initial held frame before recording a movement outcome')
    folder = studio.output / 'trials'; folder.mkdir(exist_ok=True)
    for path in folder.glob('*.json'):
        old = json.loads(path.read_text())
        if old['inspection_id'] == inspection['id']:
            raise ValueError('This held frame is already recorded; capture the next independent placement')
    commanded, actual = number(payload.get('commanded_mm')), number(payload.get('actual_mm'))
    if (commanded is None) != (actual is None) or (commanded is not None and (commanded <= 0 or actual < 0)):
        raise ValueError('For travel error enter positive commanded distance and nonnegative independently measured travel together')
    stop_error = number(payload.get('stop_error_mm'))
    position = dict(studio.state['positioning'])
    studio.save_observation()
    from .studio import now, write_json
    import hashlib
    config_hash = hashlib.sha256(json.dumps(baseline['config'] if baseline else studio.config, sort_keys=True).encode()).hexdigest()
    # A model/configuration change creates a separate summary, never a pooled result.
    record = baseline['record'] if baseline else studio.record
    models = {'model': record.get('model', {}), 'settings': record.get('settings', {})}
    model_hash = hashlib.sha256(json.dumps(models, sort_keys=True).encode()).hexdigest()
    row = {'trial_id': secrets.token_hex(8), 'created_at': now(), 'session': session, 'specimen': specimen,
           'inspection_id': inspection['id'], 'run_id': studio.state['run_id'], 'mode': baseline['mode'] if baseline else studio.state['mode'],
           'baseline_run_id': baseline['run_id'] if baseline else studio.state['run_id'],
           'configuration_changed_during_trial': bool(baseline and baseline['config'] != studio.config),
           'config_sha256': config_hash, 'model_sha256': model_hash, 'models': models,
           # The settings themselves (camera mapping, stop line, belt scale), so the trial can be
           # re-measured later even after the station is recalibrated.
           'station_config': deepcopy(baseline['config'] if baseline else studio.config),
           'camera_input': studio.state['camera'].get('input_kind', 'usb'),
           'expected': expected, 'predicted': predicted, 'tp': tp, 'fp': predicted-tp, 'fn': expected-tp,
           'surface_review': review, 'motion_outcome': outcome,
           'condition':condition, 'anomaly_summary':deepcopy(inspection.get('summary',{})),
           'commanded_mm': commanded, 'actual_mm': actual,
           'travel_error_mm': None if actual is None else actual-commanded,
           'independent_stop_error_mm': stop_error, 'camera_positioning': position,
           'timing': payload.get('timing'), 'detection': payload.get('detection'),
           'model_version': (record.get('model') or {}).get('model_folder'),
           'bring_in': payload.get('bring_in') or [],
           'notes': str(payload.get('notes', ''))[:2000],
           'limitations': 'Counts and surface review are operator-reviewed. IoU needs independent masks. Travel and stop errors are entered independent measurements; camera residual is separate.'}
    write_json(folder / (row['trial_id'] + '.json'), row)
    if baseline: pending_path.unlink()
    return row


def trials(studio):
    return [json.loads(p.read_text()) for p in sorted((studio.output/'trials').glob('*.json'))]


def summary(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row['session'], row['mode'], row['config_sha256'], row['model_sha256'])].append(row)
    result = []
    for (session, mode, config, model), group in groups.items():
        tp, fp, fn = (sum(r[k] for r in group) for k in ('tp', 'fp', 'fn'))
        stats = {}
        for key in ('travel_error_mm', 'independent_stop_error_mm'):
            values = [r[key] for r in group if r[key] is not None]
            stats[key] = {'n': len(values), 'bias': float(np.mean(values)) if values else None,
                'mae': float(np.mean(np.abs(values))) if values else None,
                'rmse': float(np.sqrt(np.mean(np.square(values)))) if values else None,
                'sample_sd': float(np.std(values, ddof=1)) if len(values)>1 else None,
                'max_absolute': float(np.max(np.abs(values))) if values else None}
        attempted = [r for r in group if r['motion_outcome'] != 'not_attempted']
        intact = [r for r in group if r.get('condition')=='intact']
        intact_scored = [r for r in intact if r.get('anomaly_summary',{}).get('surfaces_flagged',0)+r.get('anomaly_summary',{}).get('surfaces_within_normal',0)>0]
        result.append({'session':session, 'mode':mode, 'config_sha256':config, 'model_sha256':model,
            'trials':len(group), 'specimens':len({r['specimen'] for r in group}), 'tp':tp,'fp':fp,'fn':fn,
            'precision':tp/(tp+fp) if tp+fp else None, 'recall':tp/(tp+fn) if tp+fn else None,
            'motion_attempts':len(attempted), 'motion_successes':sum(r['motion_outcome']=='success' for r in attempted),
            'changed_configuration_trials':sum(r.get('configuration_changed_during_trial',False) for r in group),
            'intact_trials':len(intact), 'intact_trials_anomaly_scored':len(intact_scored),
            'intact_trials_flagged':sum(r['anomaly_summary'].get('surfaces_flagged',0)>0 for r in intact_scored),
            'surface_iou':None, 'errors':stats})
    return result


def csv_bytes(rows):
    out = io.StringIO(newline='')
    keys = ['trial_id','session','specimen','mode','run_id','baseline_run_id','configuration_changed_during_trial','config_sha256','model_sha256','camera_input',
        'expected','predicted','tp','fp','fn','surface_review','condition','motion_outcome','commanded_mm','actual_mm',
        'travel_error_mm','independent_stop_error_mm','camera_stop_error_mm','camera_positioning_status',
        'created_at','positioning_method','photo2_gap_mm','model_version','detection_score','pad_length_mm','start_gap_mm','bring_in_moves','moves','corrections','reverses','approach_mm','approach_measured_mm',
        'approach_progress_error_mm','final_gap_mm','travel_commanded_mm','travel_measured_mm','move_time_s',
        'capture_s','detection_s','positioning_s','total_s','failure','notes']
    writer = csv.DictWriter(out, fieldnames=keys, extrasaction='ignore'); writer.writeheader()
    for row in rows:
        position = row.get('camera_positioning') or {}
        steps, timing, detection = position.get('steps') or [], row.get('timing') or {}, row.get('detection') or {}
        approach = steps[0] if steps else {}
        scores = [v for v in detection.get('scores') or [] if v is not None]
        row = {**row, 'camera_stop_error_mm': position.get('camera_stop_error_mm'),
               'camera_positioning_status': position.get('status'),
               'detection_score': max(scores) if scores else None, 'pad_length_mm': detection.get('pad_length_along_belt_mm'),
               'start_gap_mm': detection.get('start_gap_mm'), 'moves': len(steps) if position else None,
               'corrections': max(0, len(steps) - 1) if steps else None,
               'reverses': sum(st.get('kind') == 'reverse' for st in steps) if position else None,
               'bring_in_moves': len(row.get('bring_in') or []),
               'positioning_method': position.get('method', 'iterative' if position.get('steps') else None),
               'photo2_gap_mm': position.get('measured_gap_mm'),
               'approach_mm': approach.get('commanded_mm'), 'approach_measured_mm': approach.get('measured_progress_mm'),
               'approach_progress_error_mm': approach.get('progress_error_mm'), 'final_gap_mm': position.get('final_gap_mm'),
               'travel_commanded_mm': position.get('travel_commanded_mm'), 'travel_measured_mm': position.get('travel_measured_mm'),
               'move_time_s': position.get('move_time_s'), 'failure': position.get('error'), **timing}
        # Prevent operator text becoming a spreadsheet formula on CSV open.
        writer.writerow({k: ("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in row.items()})
    return out.getvalue().encode()
