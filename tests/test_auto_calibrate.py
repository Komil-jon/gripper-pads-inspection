"""Checkerboard auto-calibration on a synthetic perspective image with known geometry."""
import importlib.util
from pathlib import Path
import sys
import unittest

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
spec = importlib.util.spec_from_file_location('auto_calibrate', ROOT / 'scripts/station/auto_calibrate.py')
ac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac)
from gripper_station.calibration import calibrate  # noqa: E402

PX, SQ = 10, 18


def render(shift_mm=0.0):
    w, h = 10 * SQ * PX, 8 * SQ * PX
    board = np.full((h + 200, w + 200), 255, np.uint8)
    for r in range(8):
        for c in range(10):
            if (r + c) % 2 == 0:
                board[100 + r * SQ * PX:100 + (r + 1) * SQ * PX, 100 + c * SQ * PX:100 + (c + 1) * SQ * PX] = 0
    src = np.float32([[0, 0], [w + 200, 0], [w + 200, h + 200], [0, h + 200]])
    dst = np.float32([[180, 140], [780, 170], [760, 1100], [200, 1060]])
    matrix = cv2.getPerspectiveTransform(src, dst) @ np.float32([[1, 0, 0], [0, 1, shift_mm * PX], [0, 0, 1]])
    image = cv2.warpPerspective(board, matrix, (960, 1280), borderValue=90)
    return cv2.cvtColor(cv2.GaussianBlur(image, (3, 3), 0), cv2.COLOR_GRAY2BGR)


class AutoCalibrationTest(unittest.TestCase):
    def test_mapping_and_belt_travel_from_checkerboard(self):
        grid = ac.detect_board(render(), (9, 7))
        self.assertEqual(grid.shape, (7, 9, 2))
        points = ac.mapping_points(grid, SQ, 'down', [960, 1280], 'synthetic', 'test plane')
        self.assertEqual(len(points['fit']['image_xy_px']) + len(points['check']['image_xy_px']), 63)
        camera = calibrate(points, 0.5)
        self.assertLess(camera['check_max_error_mm'], 0.5)
        start = ac.board_s(grid, camera['homography_px_to_st_mm'])
        moved = ac.board_s(ac.detect_board(render(27), (9, 7)), camera['homography_px_to_st_mm'])
        self.assertAlmostEqual(moved - start, 27.0, delta=0.1)

    def test_travel_direction_sets_sign_of_s(self):
        grid = ac.detect_board(render(), (9, 7))
        _, down, _ = ac.board_st(grid, SQ, 'down')
        _, up, _ = ac.board_st(grid, SQ, 'up')
        xy = grid.reshape(-1, 2)
        lowest = int(np.argmax(xy[:, 1]))  # the corner lowest in the image
        self.assertAlmostEqual(down[lowest, 0], down[:, 0].max())
        self.assertAlmostEqual(up[lowest, 0], 0.0)

    def test_missing_board_returns_none(self):
        self.assertIsNone(ac.detect_board(np.full((200, 200, 3), 128, np.uint8), (9, 7)))



class StudioAutoCameraTest(unittest.TestCase):
    def setUp(self):
        import tempfile, threading
        from gripper_station.studio import Studio
        from gripper_station.httpd import create_server
        sys.path.insert(0, str(ROOT / 'tests'))
        from test_studio import FakePipeline
        self.temp = tempfile.TemporaryDirectory()
        self.studio = Studio(output=Path(self.temp.name), pipeline_factory=FakePipeline)
        self.server = create_server(self.studio, 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.studio.close(); self.thread.join(); self.temp.cleanup()

    def hold(self, image_bgr):
        from PIL import Image
        self.studio.frame = Image.fromarray(image_bgr[:, :, ::-1].copy())
        self.studio.state['camera']['source'] = 'camera_capture'

    def post(self, payload):
        import json, urllib.request, urllib.error
        request = urllib.request.Request(self.base + '/api/calibration/auto-camera', data=json.dumps(payload).encode(),
                                         headers={'X-Station-Token': self.studio.token, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.loads(response.read() or b'{}')
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read() or b'{}')

    def test_button_calibrates_from_held_checkerboard(self):
        self.hold(render())
        status, _ = self.post({'measured_bar_mm': 100, 'travel': 'down', 'max_error_mm': 1.0})
        self.assertLess(status, 300)
        camera = self.studio.config['camera']
        self.assertTrue(camera['calibrated'])
        self.assertLess(camera['check_max_error_mm'], 1.0)
        self.assertEqual(camera['auto_calibration']['corners'], 63)

    def test_strict_limit_and_missing_board_are_rejected(self):
        self.hold(render())
        status, body = self.post({'measured_bar_mm': 100, 'travel': 'down', 'max_error_mm': 0.001})
        self.assertGreaterEqual(status, 400)
        self.assertIn('exceeds limit', body['error'])
        self.hold(np.full((1280, 960, 3), 120, np.uint8))
        status, body = self.post({'measured_bar_mm': 100, 'travel': 'down', 'max_error_mm': 1.0})
        self.assertGreaterEqual(status, 400)
        self.assertIn('Checkerboard not found', body['error'])
        self.assertNotEqual(self.studio.config['camera'].get('calibration_id'), None)



class StopLineWidthTest(StudioAutoCameraTest):
    def test_stop_line_sets_usable_width_until_laser_is_measured(self):
        from PIL import Image
        self.hold(render())
        status, _ = self.post({'measured_bar_mm': 100, 'travel': 'down', 'max_error_mm': 1.0})
        self.assertLess(status, 300)
        self.studio.inspect(Image.fromarray(render()[:, :, ::-1].copy()), 'camera_capture')
        version = self.studio.state['camera'].get('frame_version')
        self.studio.define_stop_line([[230, 950], [740, 950]], [960, 1280], version, clearance=5, tolerance=.5)
        stop = self.studio.config['positioning']['stop_line']
        self.assertEqual(self.studio.config['scan']['usable_t_range_mm'], stop['t_range_mm'])
        self.studio.config['scan']['usable_t_range_measured'] = True
        self.studio.config['scan']['usable_t_range_mm'] = [-10, 10]
        self.studio.inspect(Image.fromarray(render()[:, :, ::-1].copy()), 'camera_capture')
        version = self.studio.state['camera'].get('frame_version')
        self.studio.define_stop_line([[230, 950], [740, 950]], [960, 1280], version, clearance=5, tolerance=.5)
        self.assertEqual(self.studio.config['scan']['usable_t_range_mm'], [-10, 10])


    def test_marking_the_line_keeps_settings_changed_after_the_frame_was_held(self):
        from copy import deepcopy
        from PIL import Image
        self.hold(render())
        status, _ = self.post({'measured_bar_mm': 100, 'travel': 'down', 'max_error_mm': 1.0})
        self.assertLess(status, 300)
        self.studio.inspect(Image.fromarray(render()[:, :, ::-1].copy()), 'camera_capture')
        version = self.studio.state['camera'].get('frame_version')
        # The belt scale is measured while this frame is held.
        config = deepcopy(self.studio.config)
        config['conveyor'].update(calibrated=True, pulses_per_mm=147.9)
        self.studio.update_config(config)
        self.studio.define_stop_line([[230, 950], [740, 950]], [960, 1280], version, clearance=5, tolerance=.5)
        self.assertEqual(self.studio.config['conveyor']['pulses_per_mm'], 147.9)
        # A new camera mapping after the frame was held: the marks must be redone on a new frame.
        config = deepcopy(self.studio.config)
        config['camera']['homography_px_to_st_mm'][0][2] += 1.0
        config['positioning']['stop_line'] = None
        self.studio.update_config(config)
        with self.assertRaisesRegex(ValueError, 'capture & hold a camera frame again'):
            self.studio.define_stop_line([[230, 950], [740, 950]], [960, 1280], version, clearance=5, tolerance=.5)


class PhoneIdentityTest(unittest.TestCase):
    def test_new_webview_device_id_with_same_stream_is_the_same_camera(self):
        from gripper_station.calibration import same_phone_stream
        source = 'phone:ad23:1920:1440:portrait-1280'
        self.assertTrue(same_phone_stream(source, 'ff91:1920:1440:portrait-1280'))
        self.assertFalse(same_phone_stream(source, 'ad23:1280:720:portrait-1280'))
        self.assertFalse(same_phone_stream(None, 'ad23:1920:1440:portrait-1280'))


class FakeConveyor:
    def __init__(self, world, true_ppm):
        self.world, self.true_ppm, self.moves = world, true_ppm, []

    def move(self, spec, stop_event=None, on_progress=None):
        self.moves.append(spec['pulses'])
        self.world['shift_mm'] += spec['pulses'] / self.true_ppm
        return {'pulses_emitted': spec['pulses'], 'position_feedback': 'unavailable'}

    def stop(self):
        pass

    def close(self):
        pass


class ReversingConveyor(FakeConveyor):
    """Reverses, with 0.5 mm of belt slack lost at every change of direction."""
    can_reverse, slack_mm = True, 0.5

    def __init__(self, world, true_ppm):
        super().__init__(world, true_ppm)
        self.last, self.directions = 'forward', []

    def move(self, spec, stop_event=None, on_progress=None):
        direction = spec.get('direction', 'forward')
        travel = max(0.0, spec['pulses'] / self.true_ppm - (self.slack_mm if direction != self.last else 0.0))
        self.world['shift_mm'] += -travel if direction == 'reverse' else travel
        self.last = direction
        self.directions.append(direction)
        self.moves.append(spec['pulses'])
        return {'pulses_emitted': spec['pulses'], 'position_feedback': 'unavailable'}


class StudioBeltCalibrationTest(StudioAutoCameraTest):
    def wait_idle(self):
        import time
        for _ in range(600):
            if not self.studio.state['busy']:
                return
            time.sleep(0.02)
        self.fail('Studio operation did not finish')

    def setup_fake_hardware(self, true_ppm=40):
        from PIL import Image
        world = {'shift_mm': 0.0}
        self.studio.state['mode'] = 'hardware'
        self.studio.conveyor = FakeConveyor(world, true_ppm)
        self.studio.state['camera']['connected'] = True
        self.studio._capture_for_position = lambda after: Image.fromarray(render(world['shift_mm'])[:, :, ::-1].copy())
        return world

    def run_until_done(self, world, start):
        """Run as Studio does (submit), sliding the board back whenever asked."""
        start()
        self.wait_idle()
        for _ in range(6):
            state = self.studio.state.get('belt_calibration', {})
            if state.get('status') != 'needs_reposition':
                break
            world['shift_mm'] = 0.0
            start()
            self.wait_idle()
        self.assertIsNone(self.studio.state.get('error'), self.studio.state.get('error'))
        return self.studio.state['belt_calibration']

    def test_belt_measure_through_studio_operation_and_ruler_check(self):
        from gripper_station import belt_calibration
        self.hold(render())
        status, _ = self.post({'measured_bar_mm': 100, 'travel': 'down', 'max_error_mm': 1.0})
        self.assertLess(status, 300)
        world = self.setup_fake_hardware()
        options = {'probe_pulses': 200, 'fit_mm': (4, 8), 'repeats': 2, 'settle_s': 0}
        state = self.run_until_done(world, lambda: self.studio.submit(
            'belt_calibration', lambda: belt_calibration.measure(self.studio, options)))
        self.assertEqual(state['status'], 'done', state['message'])
        belt = self.studio.config['conveyor']
        self.assertTrue(belt['calibrated'])
        self.assertAlmostEqual(belt['pulses_per_mm'], 40, delta=0.4)
        self.assertLessEqual(belt['position_speed_mm_s'] * belt['pulses_per_mm'], 2000)
        self.studio.submit('ruler', lambda: belt_calibration.ruler_move(self.studio, 20))
        self.wait_idle()
        summary = belt_calibration.ruler_record(self.studio, 20.3)
        self.assertEqual(summary['n'], 1)
        self.assertAlmostEqual(summary['mean_error_mm'], 0.3, delta=0.05)
        with self.assertRaises(ValueError):
            belt_calibration.ruler_record(self.studio, 20.0)
        # Every calibration and ruler check is kept for the repeatability analysis.
        import json
        history = [json.loads(line) for line in (self.studio.output / 'calibration_history.jsonl').read_text().splitlines()]
        self.assertEqual([h['kind'] for h in history], ['camera', 'belt', 'ruler_check'])
        self.assertAlmostEqual(history[1]['pulses_per_mm'], belt['pulses_per_mm'])
        self.assertIn('travel_alignment', history[1])

    def test_board_is_reversed_back_without_the_operator(self):
        from gripper_station import belt_calibration
        self.hold(render())
        status, _ = self.post({'measured_bar_mm': 100, 'travel': 'down', 'max_error_mm': 1.0})
        self.assertLess(status, 300)
        world = self.setup_fake_hardware()
        belt = self.studio.conveyor = ReversingConveyor(world, 40)
        options = {'probe_pulses': 200, 'fit_mm': (10, 20, 30), 'repeats': 3, 'settle_s': 0}
        self.studio.submit('belt_calibration', lambda: belt_calibration.measure(self.studio, options))
        self.wait_idle()
        state = self.studio.state['belt_calibration']
        self.assertEqual(state['status'], 'done', state['message'])  # never asked to slide the board back
        self.assertIn('reverse', belt.directions)
        self.assertGreater(len(state.get('returns', [])), 0)
        # The slack after each reverse is taken up before measuring, so the scale is unbiased.
        self.assertAlmostEqual(self.studio.config['conveyor']['pulses_per_mm'], 40, delta=0.4)

    def test_one_click_setup_calibrates_camera_and_belt(self):
        from gripper_station import auto_setup, belt_calibration
        world = self.setup_fake_hardware(true_ppm=150)
        original = belt_calibration.DEFAULT.copy()
        belt_calibration.DEFAULT.update(probe_pulses=600, fit_mm=(4, 8), repeats=2, settle_s=0)
        try:
            payload = {'measured_bar_mm': 100, 'travel': 'down', 'max_error_mm': 1.0}
            state = self.run_until_done(world, lambda: self.studio.submit(
                'calibrating', lambda: auto_setup.calibrate_all(self.studio, payload)))
        finally:
            belt_calibration.DEFAULT.clear(); belt_calibration.DEFAULT.update(original)
        self.assertEqual(state['status'], 'done', state['message'])
        config = self.studio.config
        self.assertTrue(config['camera']['calibrated'])
        self.assertEqual(config['camera']['auto_calibration']['corners'], 63)
        self.assertAlmostEqual(config['conveyor']['pulses_per_mm'], 150, delta=1.5)
        self.assertLessEqual(config['conveyor']['position_speed_mm_s'] * config['conveyor']['pulses_per_mm'], 2000)

    def test_arduino_autoconnect_needs_one_likely_port(self):
        from gripper_station import auto_setup
        self.studio.ports = lambda: [{'device': '/dev/cu.Bluetooth-Incoming-Port', 'description': 'n/a'}]
        with self.assertRaises(ValueError):
            auto_setup.connect_arduino(self.studio)
        opened = []
        self.studio.ports = lambda: [{'device': '/dev/cu.usbserial-310', 'description': 'USB Serial'},
                                     {'device': '/dev/cu.Bluetooth-Incoming-Port', 'description': 'n/a'}]
        self.studio.connect_conveyor = lambda port: opened.append(port)
        auto_setup.connect_arduino(self.studio)
        self.assertEqual(opened, ['/dev/cu.usbserial-310'])
        self.assertEqual(self.studio.state['mode'], 'hardware')

    def test_refuses_without_hardware_or_camera_calibration(self):
        from gripper_station import belt_calibration
        with self.assertRaises(ValueError):
            belt_calibration.measure(self.studio)


if __name__ == '__main__':
    unittest.main()
