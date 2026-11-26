"""Quick trials: one-press run recording itself, live stats and the auto-start state machine."""
from pathlib import Path
import sys
import tempfile
import time
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))
from gripper_station import quick_run  # noqa: E402
from gripper_station.studio import Studio  # noqa: E402
from test_studio import FakeBelt, FakePipeline  # noqa: E402


class UniquePipeline(FakePipeline):
    count = 0

    def inspect(self, image, source):
        record, overlay = super().inspect(image, source)
        UniquePipeline.count += 1
        record['inspection_id'] = f'fake-{UniquePipeline.count}'
        return record, overlay


class QuickRunTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.studio = Studio(output=Path(self.temp.name), pipeline_factory=UniquePipeline)
        s = self.studio
        s.state['mode'] = 'hardware'
        s.conveyor = FakeBelt()
        s.state['camera']['connected'] = True
        s.config['camera']['calibrated'] = True
        s.config['conveyor']['calibrated'] = True
        s.config.setdefault('positioning', {})['stop_line'] = {'s_mm': 50}
        s._capture_for_position = lambda after: Image.new('RGB', (640, 480), 'gray')
        original_inspect = s.inspect

        def inspect(image, source='photo'):
            original_inspect(image, source)
            s.plan = {'fake_plan': True}  # planning itself is covered by the station tests
        s.inspect = inspect
        self.errors = iter([0.4, -0.2, 0.1])

        def position():
            with s.lock:
                s.state['positioning'] = {'status': 'at_line', 'gap_mm': 0, 'corrections': 1,
                                          'camera_stop_error_mm': next(self.errors)}
        s.position = position

    def tearDown(self):
        self.studio.close()
        self.temp.cleanup()

    def test_each_run_records_a_trial_and_updates_stats(self):
        for name in ('P01', 'P02', 'P03'):
            last = quick_run.run_once(self.studio, name)
            self.assertEqual(last['motion'], 'success')
        stats = self.studio.state['quick']['stats']
        self.assertEqual((stats['trials'], stats['motion_successes'], stats['n']), (3, 3, 3))
        self.assertAlmostEqual(stats['bias_mm'], 0.1)
        self.assertAlmostEqual(stats['max_abs_mm'], 0.4)
        self.assertFalse((self.studio.output / 'trial-pending.json').exists())

    def test_pad_partly_out_of_view_is_brought_in_and_logged(self):
        s = self.studio
        s.config['camera']['homography_px_to_st_mm'] = [[.1, 0, 0], [0, .1, 0], [0, 0, 1]]  # x px -> s mm
        s.config['conveyor'].update(pulses_per_mm=40, position_speed_mm_s=10, acceleration_mm_s2=10, max_cycle_travel_mm=300)
        inspect_calls = []
        base_inspect = Studio.inspect.__get__(s)

        def inspect(image, source='photo'):
            base_inspect(image, source)
            inspect_calls.append(1)
            s.record['objects'][0]['detection_bbox_xyxy_px'] = [0, 100, 60, 200]  # at the upstream edge, s < 50
            in_view = len(inspect_calls) >= 3  # in view after two moves
            s.plan = {'fake_plan': True} if in_view else None
            s.state['plan_error'] = None if in_view else 'Pad is outside the validated camera ROI'
        s.inspect = inspect
        last = quick_run.run_once(s, 'P07')
        self.assertEqual(last['motion'], 'success')
        row = next(r for r in __import__('gripper_station.evaluation', fromlist=['trials']).trials(s) if r['specimen'] == 'P07')
        self.assertEqual([m['direction'] for m in row['bring_in']], ['forward', 'forward'])
        self.assertTrue(row['bring_in'][-1]['in_view_after'])
        self.assertEqual(len(s.conveyor.moves), 2)

    def test_failed_move_is_recorded_not_lost(self):
        def broken():
            raise ValueError('Pad is at or beyond the stop boundary')
        self.studio.position = broken
        last = quick_run.run_once(self.studio, 'P05')
        self.assertEqual(last['motion'], 'failed')
        self.assertIn('beyond the stop boundary', last['problem'])
        stats = self.studio.state['quick']['stats']
        self.assertEqual((stats['trials'], stats['motion_attempts'], stats['motion_successes']), (1, 1, 0))

    def test_refused_plan_is_recorded_as_not_attempted_with_reason(self):
        original = self.studio.inspect

        def no_plan(image, source='photo'):
            original(image, source)
            self.studio.plan = None
            self.studio.state['plan_error'] = 'Pad is outside the validated camera ROI'
        self.studio.inspect = no_plan
        last = quick_run.run_once(self.studio, 'P01')
        self.assertEqual(last['motion'], 'not_attempted')
        self.assertIn('outside the validated camera ROI', last['problem'])
        self.assertEqual(self.studio.state['quick']['stats']['motion_attempts'], 0)

    def test_refuses_without_stop_line(self):
        self.studio.config['positioning']['stop_line'] = None
        with self.assertRaises(ValueError):
            quick_run.run_once(self.studio)


class AutoStarterTest(unittest.TestCase):
    def test_arms_on_empty_belt_ignores_fixed_parts_and_starts_once_per_pad(self):
        studio = type('S', (), {})()
        studio.state = {'busy': False}
        import threading
        studio.lock = threading.Lock()
        fixed = [0, 900, 60, 1000]  # station hardware always detected
        frames = iter([[fixed], [fixed], [fixed],                       # empty belt: arm
                       [fixed, [400, 100, 500, 220]],                    # pad placed (moving)
                       [fixed, [420, 110, 520, 230]],
                       [fixed, [421, 110, 521, 230]], [fixed, [421, 111, 521, 231]],
                       [fixed, [421, 111, 521, 231]], [fixed, [421, 111, 521, 231]],  # still -> start
                       [fixed, [420, 700, 520, 820]],                    # pad at line after run: not armed
                       [fixed, [420, 700, 520, 820]], [fixed], [fixed]])  # cleared -> armed again
        started = []
        auto = quick_run.AutoStarter(studio, detector=lambda: next(frames), starter=lambda: started.append(1))
        for _ in range(13):
            auto.step()
        self.assertEqual(started, [1])
        self.assertEqual(auto.state, 'armed')

    def test_two_pads_do_not_start(self):
        studio = type('S', (), {})()
        studio.state = {'busy': False}
        import threading
        studio.lock = threading.Lock()
        two = [[100, 100, 200, 200], [400, 100, 500, 200]]
        frames = iter([[], [], two, two, two, two, two, two])
        started = []
        auto = quick_run.AutoStarter(studio, detector=lambda: next(frames), starter=lambda: started.append(1))
        for _ in range(8):
            auto.step()
        self.assertEqual(started, [])
        self.assertIn('one pad at a time', studio.state['quick']['message'])


if __name__ == '__main__':
    unittest.main()
