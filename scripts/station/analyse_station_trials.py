"""Report station calibration checks and positioning-pilot trials.

Inputs (all measured by the operator; nothing is inferred):
  --trials      Studio Trials CSV export (one row per recorded trial, failures included)
  --plan        run sheet from make_trial_plan.py (optional: placement codes; matched
                on Studio trial ID written in the sheet, else on specimen + order)
  --belt-log    pulse_test.py log with actual_mm filled in (role fit / validation)
  --config      exported Studio station configuration (camera check errors)
  --calibration auto_calibrate.py output folder(s) with camera_result.json / belt_result.json

Stop error: Studio's camera estimate (camera_stop_error_mm) is reported for every
run; ruler readings (independent_stop_error_mm) on spot-check runs validate it,
and their camera-minus-ruler differences are reported separately.

Writes tables (CSV/JSON), plots and SUMMARY.md to --output. Blank measurements stay
missing, never zero. Intervals are 95%: Wilson for proportions, t for the mean error.
"""
import argparse
import csv
import json
import math
import statistics
from pathlib import Path

# Two-sided 95% Student t critical values (df 1..30); df > 30 uses 1.96 + small correction.
T95 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145,
       2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]


def t95(df):
    return T95[df - 1] if df <= 30 else 1.96 + 2.4 / df


def wilson(k, n):
    if not n:
        return None
    p, z = k / n, 1.96
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [max(0.0, centre - half), min(1.0, centre + half)]


def number(value):
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def error_stats(values):
    values = [v for v in values if v is not None]
    n = len(values)
    if not n:
        return {'n': 0}
    mean = statistics.mean(values)
    sd = statistics.stdev(values) if n > 1 else None
    out = {'n': n, 'bias_mm': mean, 'mae_mm': statistics.mean(abs(v) for v in values),
           'rmse_mm': math.sqrt(statistics.mean(v * v for v in values)), 'sample_sd_mm': sd,
           'max_abs_mm': max(abs(v) for v in values), 'min_mm': min(values), 'max_mm': max(values)}
    if sd is not None:
        half = t95(n - 1) * sd / math.sqrt(n)
        out['bias_95ci_mm'] = [mean - half, mean + half]
    return out


def write_csv(path, rows):
    if not rows:
        return
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)


def fmt(value, digits=2):
    if value is None:
        return '—'
    if isinstance(value, list):
        return '[' + ', '.join(fmt(v, digits) for v in value) + ']'
    return f'{value:.{digits}f}' if isinstance(value, float) else str(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--trials', type=Path, required=True)
    parser.add_argument('--plan', type=Path)
    parser.add_argument('--belt-log', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--calibration', type=Path, nargs='*', default=[])
    parser.add_argument('--session', help='Only analyse this Studio session ID')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output
    (out / 'tables').mkdir(parents=True, exist_ok=True)
    trials = list(csv.DictReader(args.trials.open()))
    if args.session:
        trials = [t for t in trials if t['session'] == args.session]
    plan = list(csv.DictReader(args.plan.open())) if args.plan else []
    by_trial_id = {p['studio_trial_id']: p for p in plan if p.get('studio_trial_id')}
    for t in trials:
        p = by_trial_id.get(t['trial_id'], {})
        t['placement'] = p.get('placement', '')
        t['run'] = p.get('run', '')
    report = {'source_trials_csv': str(args.trials), 'trials': len(trials)}

    # Frozen-protocol check: one config and one model hash per session.
    groups = {(t['session'], t['config_sha256'], t['model_sha256'], t['mode']) for t in trials}
    report['protocol_groups'] = [dict(zip(['session', 'config_sha256', 'model_sha256', 'mode'], g)) for g in groups]
    report['changed_configuration_trials'] = sum(t['configuration_changed_during_trial'] == 'True' for t in trials)

    tp, fp, fn = (sum(int(t[k]) for t in trials) for k in ('tp', 'fp', 'fn'))
    detection = {'tp': tp, 'fp': fp, 'fn': fn,
                 'precision': tp / (tp + fp) if tp + fp else None, 'precision_95ci': wilson(tp, tp + fp),
                 'recall': tp / (tp + fn) if tp + fn else None, 'recall_95ci': wilson(tp, tp + fn),
                 'note': 'Operator-matched counts from the held initial frame, not IoU-matched boxes.'}
    attempts = [t for t in trials if t['motion_outcome'] != 'not_attempted']
    success = sum(t['motion_outcome'] == 'success' for t in attempts)
    motion = {'attempts': len(attempts), 'successes': success,
              'success_rate': success / len(attempts) if attempts else None, 'success_95ci': wilson(success, len(attempts)),
              'not_attempted': len(trials) - len(attempts)}
    stop_all = error_stats([number(t['independent_stop_error_mm']) for t in trials])
    stop_success = error_stats([number(t['independent_stop_error_mm']) for t in attempts if t['motion_outcome'] == 'success'])
    camera_stop = error_stats([number(t.get('camera_stop_error_mm')) for t in trials])
    paired = [(number(t.get('camera_stop_error_mm')), number(t['independent_stop_error_mm'])) for t in trials]
    paired = [(c, m) for c, m in paired if c is not None and m is not None]
    agreement = error_stats([c - m for c, m in paired])
    by_group = []
    for key in ('placement', 'specimen'):
        for value in sorted({t[key] for t in trials if t[key]}):
            subset = [t for t in trials if t[key] == value]
            by_group.append({'group': key, 'value': value, 'trials': len(subset),
                             'motion_successes': sum(t['motion_outcome'] == 'success' for t in subset),
                             **error_stats([number(t['independent_stop_error_mm']) for t in subset])})
    travel = error_stats([number(t['travel_error_mm']) for t in trials])
    report.update({'stop_error_camera_all_runs': camera_stop, 'camera_minus_ruler_on_spot_checks': agreement})
    report.update({'detection': detection, 'motion': motion, 'stop_error_all_measured': stop_all,
                   'stop_error_successful_moves': stop_success, 'trial_travel_error': travel})
    write_csv(out / 'tables' / 'stop_error_by_group.csv', by_group)
    write_csv(out / 'tables' / 'trials_used.csv', trials)

    if args.belt_log:
        log = [r for r in csv.DictReader(args.belt_log.open()) if r['result'].startswith('DONE')]
        fit = [r for r in log if r['role'] == 'fit' and number(r['actual_mm'])]
        val = [r for r in log if r['role'] == 'validation' and number(r['actual_mm'])]
        belt = {'fit_samples': len(fit), 'validation_samples': len(val),
                'failed_or_unmeasured_attempts': sum(1 for r in csv.DictReader(args.belt_log.open())) - len(fit) - len(val)}
        if fit:
            ppm = sum(int(r['pulses']) for r in fit) / sum(number(r['actual_mm']) for r in fit)
            belt['pulses_per_mm_total_ratio'] = ppm
            rows = []
            for r in val:
                predicted = int(r['pulses']) / ppm
                actual = number(r['actual_mm'])
                rows.append({'pulses': r['pulses'], 'predicted_mm': predicted, 'measured_mm': actual,
                             'error_mm': actual - predicted, 'error_percent': 100 * (actual - predicted) / predicted,
                             'measured_on': r.get('measured_on', ''), 'instrument': r.get('instrument', '')})
            belt['validation'] = error_stats([r['error_mm'] for r in rows])
            belt['validation_percent'] = error_stats([r['error_percent'] for r in rows])
            write_csv(out / 'tables' / 'belt_scale_validation.csv', rows)
        report['belt_scale'] = belt
    for folder in args.calibration:
        for name in ('camera_result.json', 'belt_result.json'):
            if (folder / name).is_file():
                report.setdefault('auto_calibration', {})[name[:-5]] = json.loads((folder / name).read_text())
    if args.config:
        config = json.loads(args.config.read_text())
        camera, conveyor = config.get('camera', {}), config.get('conveyor', {})
        stop = config.get('stop_line') or config.get('positioning', {}).get('stop_line')
        report['calibration'] = {'camera_calibrated': camera.get('calibrated'), 'calibration_id': camera.get('calibration_id'),
                                 'image_size_px': camera.get('image_size_px'),
                                 'check_max_error_mm': camera.get('check_max_error_mm'),
                                 'check_rms_error_mm': camera.get('check_rms_error_mm'),
                                 'conveyor_calibrated': conveyor.get('calibrated'),
                                 'pulses_per_mm_in_config': conveyor.get('pulses_per_mm'), 'stop_line': stop}

    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        measured = [(t, number(t['independent_stop_error_mm'])) for t in trials]
        measured = [(t, v) for t, v in measured if v is not None]
        if measured:
            fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
            order = list(range(1, len(measured) + 1))
            colours = ['#2a7' if t['motion_outcome'] == 'success' else '#c33' for t, _ in measured]
            axes[0].axhline(0, color='#888', lw=0.8)
            axes[0].scatter(order, [v for _, v in measured], c=colours, s=18)
            axes[0].set_xlabel('Recorded trial order'); axes[0].set_ylabel('Signed stop error (mm)\n+ beyond target, − short')
            axes[0].set_title('Stop error by trial (red = failed move)', fontsize=10)
            placements = sorted({t['placement'] for t, _ in measured if t['placement']}) or ['all']
            data = [[v for t, v in measured if (t['placement'] == p or p == 'all')] for p in placements]
            axes[1].axhline(0, color='#888', lw=0.8)
            axes[1].boxplot(data, showfliers=False)
            for i, values in enumerate(data, 1):
                axes[1].scatter([i] * len(values), values, s=14, color='#246', zorder=3)
            axes[1].set_xticks(range(1, len(placements) + 1), placements)
            axes[1].set_xlabel('Placement'); axes[1].set_title('Stop error by placement', fontsize=10)
            fig.tight_layout(); fig.savefig(out / 'stop_error.png', dpi=160); plt.close(fig)
    except ImportError:
        pass

    (out / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
    s = stop_all
    lines = ['# Station positioning pilot — results', '',
             f'Source: `{args.trials.name}`, {len(trials)} recorded trials (failures included). '
             f'Protocol groups (session/config/model): {len(groups)}; trials with configuration changed mid-trial: '
             f'{report["changed_configuration_trials"]}.', '',
             '| Measure | Result |', '| --- | --- |',
             f'| Detection TP / FP / FN (operator-matched) | {tp} / {fp} / {fn} |',
             f'| Precision (95% CI) | {fmt(detection["precision"], 3)} {fmt(detection["precision_95ci"], 3)} |',
             f'| Recall (95% CI) | {fmt(detection["recall"], 3)} {fmt(detection["recall_95ci"], 3)} |',
             f'| Motion success / attempts (95% CI) | {success} / {len(attempts)} {fmt(motion["success_95ci"], 3)} |',
             f'| Stop error, ruler spot checks: n | {s.get("n")} |',
             f'| Signed bias (95% CI), mm | {fmt(s.get("bias_mm"))} {fmt(s.get("bias_95ci_mm"))} |',
             f'| MAE / RMSE, mm | {fmt(s.get("mae_mm"))} / {fmt(s.get("rmse_mm"))} |',
             f'| Sample SD / max abs error, mm | {fmt(s.get("sample_sd_mm"))} / {fmt(s.get("max_abs_mm"))} |',
             f'| Stop error, camera (all runs): n, bias, MAE, RMSE, SD, max abs (mm) | {camera_stop.get("n")}, {fmt(camera_stop.get("bias_mm"))}, '
             f'{fmt(camera_stop.get("mae_mm"))}, {fmt(camera_stop.get("rmse_mm"))}, {fmt(camera_stop.get("sample_sd_mm"))}, {fmt(camera_stop.get("max_abs_mm"))} |',
             f'| Camera minus ruler on spot checks: n, mean, SD, max abs (mm) | {agreement.get("n")}, {fmt(agreement.get("bias_mm"))}, '
             f'{fmt(agreement.get("sample_sd_mm"))}, {fmt(agreement.get("max_abs_mm"))} |']
    auto = report.get('auto_calibration', {})
    if 'camera_result' in auto:
        c = auto['camera_result']
        lines.append(f'| Camera mapping check (auto, {c["check_points"]} points): max / RMS, mm | {fmt(c["check_max_error_mm"])} / {fmt(c["check_rms_error_mm"])} (limit {c["limit_mm"]}) |')
    if 'belt_result' in auto:
        b = auto['belt_result']
        lines.append(f'| Belt scale (auto, {b["fit_runs"]} camera runs) / ruler check errors, mm | {fmt(b["pulses_per_mm"], 4)} pulses/mm / {b["ruler_error_mm"]} |')
    if 'belt_scale' in report and report['belt_scale'].get('validation'):
        b = report['belt_scale']
        lines += [f'| Belt scale (fit samples) | {fmt(b["pulses_per_mm_total_ratio"], 4)} pulses/mm ({b["fit_samples"]}) |',
                  f'| Travel validation error, mm (n, bias, max abs) | {b["validation"]["n"]}, {fmt(b["validation"].get("bias_mm"))}, {fmt(b["validation"].get("max_abs_mm"))} |']
    if 'calibration' in report:
        c = report['calibration']
        lines += [f'| Camera check error max / RMS, mm | {fmt(c["check_max_error_mm"])} / {fmt(c["check_rms_error_mm"])} |']
    lines += ['', '![Stop error](stop_error.png)', '',
              '## What this pilot can and cannot claim', '',
              '- It shows whether the camera-guided stop works on this bench, with these specimens and settings, and exposes failure modes.',
              '- Placements of the same specimen are repeated measures, not independent specimens; per-specimen groups have only 3–5 runs and per-placement groups 2–12.',
              '- The 95% intervals are wide at this sample size; they bound the bias only for this session and setup.',
              '- It does not establish long-term repeatability, other belt loads/speeds, other camera mounts, or industrial accuracy.',
              '- Detection counts are operator-matched in the held frame, not a box-IoU benchmark.',
              '- Camera stop errors come from the same camera and mapping that control the stop, so they are trusted only as far as the ruler spot checks agree with them.']
    (out / 'SUMMARY.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
