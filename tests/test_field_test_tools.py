"""Checks for the offline field-test and station-pilot analysis helpers (synthetic inputs only)."""
import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


manifest = load('scripts/build_field_test_manifest.py', 'build_field_test_manifest')
station = load('scripts/station/analyse_station_trials.py', 'analyse_station_trials')
field = load('scripts/analyse_field_test.py', 'analyse_field_test')


class ManifestPlanTest(unittest.TestCase):
    def test_expand_assigns_specimens_and_rejects_overlap(self):
        plan = {'groups': [{'trials': [1, 2], 'material': 'PLA', 'prefix': 'PLA', 'pads': ['P01', 'P02'], 'condition': 'intact'},
                           {'trials': [3, 3], 'condition': 'negative'}]}
        rows = manifest.expand(plan)
        self.assertEqual(rows[2][2], 'P02')
        self.assertEqual(rows[3][3], 'negative')
        plan['groups'].append({'trials': [2, 2], 'condition': 'negative'})
        with self.assertRaises(ValueError):
            manifest.expand(plan)

    def test_pad_count_must_match_trials(self):
        with self.assertRaises(ValueError):
            manifest.expand({'groups': [{'trials': [1, 3], 'pads': ['P01'], 'condition': 'intact'}]})


class StatisticsTest(unittest.TestCase):
    def test_error_stats(self):
        s = station.error_stats([1.0, -1.0, 2.0, None])
        self.assertEqual(s['n'], 3)
        self.assertAlmostEqual(s['bias_mm'], 2 / 3)
        self.assertAlmostEqual(s['mae_mm'], 4 / 3)
        self.assertAlmostEqual(s['rmse_mm'], math.sqrt(2))
        self.assertAlmostEqual(s['max_abs_mm'], 2.0)
        self.assertLess(s['bias_95ci_mm'][0], s['bias_mm'])
        self.assertEqual(station.error_stats([None]), {'n': 0})

    def test_wilson_and_auroc(self):
        low, high = station.wilson(36, 36)
        self.assertEqual(high, 1.0)
        self.assertGreater(low, 0.85)
        self.assertIsNone(station.wilson(0, 0))
        self.assertEqual(field.auroc([1, 2], [3]), 1.0)
        self.assertEqual(field.auroc([1, 3], [2]), 0.5)
        self.assertIsNone(field.auroc([], [1]))


class ReferenceMaskTest(unittest.TestCase):
    def test_editor_pixels_and_studio_polygons_give_the_same_mask(self):
        import numpy as np
        polygon = {'body_polygons': [[[2, 2], [7, 2], [7, 6], [2, 6]]]}
        mask = field.ref_mask(polygon, 'body', [10, 10])
        pixels = {'body_mask': mask.copy(), 'contact_mask': np.zeros_like(mask)}
        self.assertTrue((field.ref_mask(pixels, 'body', [10, 10]) == mask).all())
        self.assertTrue(field.has_ref(polygon, 'body') and field.has_ref(pixels, 'body'))
        self.assertFalse(field.has_ref(pixels, 'contact'))


class StationReportTest(unittest.TestCase):
    def test_report_keeps_failures_and_blanks(self):
        keys = ['trial_id', 'session', 'specimen', 'mode', 'run_id', 'baseline_run_id', 'configuration_changed_during_trial',
                'config_sha256', 'model_sha256', 'camera_input', 'expected', 'predicted', 'tp', 'fp', 'fn', 'surface_review',
                'condition', 'motion_outcome', 'commanded_mm', 'actual_mm', 'travel_error_mm', 'independent_stop_error_mm', 'notes']
        rows = [dict(zip(keys, ['a', 's1', 'P01', 'hardware', 'r', 'r', 'False', 'c', 'm', 'usb', 1, 1, 1, 0, 0, 'correct', 'intact', 'success', '', '', '', '1.5', ''])),
                dict(zip(keys, ['b', 's1', 'P02', 'hardware', 'r', 'r', 'False', 'c', 'm', 'usb', 1, 2, 1, 1, 0, 'correct', 'intact', 'failed', '', '', '', '-4', 'slipped'])),
                dict(zip(keys, ['c', 's1', 'P03', 'hardware', 'r', 'r', 'False', 'c', 'm', 'usb', 1, 0, 0, 0, 1, 'not_reviewed', 'intact', 'not_attempted', '', '', '', '', '']))]
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            with (folder / 'trials.csv').open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=keys); writer.writeheader(); writer.writerows(rows)
            subprocess.run([sys.executable, str(ROOT / 'scripts/station/analyse_station_trials.py'), '--trials',
                            str(folder / 'trials.csv'), '--output', str(folder / 'out')], check=True, capture_output=True)
            result = json.loads((folder / 'out' / 'results.json').read_text())
        self.assertEqual((result['detection']['tp'], result['detection']['fp'], result['detection']['fn']), (2, 1, 1))
        self.assertEqual((result['motion']['attempts'], result['motion']['successes']), (2, 1))
        self.assertEqual(result['stop_error_all_measured']['n'], 2)
        self.assertAlmostEqual(result['stop_error_all_measured']['bias_mm'], -1.25)
        self.assertEqual(result['stop_error_successful_moves']['n'], 1)
        self.assertEqual(result['stop_error_camera_all_runs'], {'n': 0})


if __name__ == '__main__':
    unittest.main()
