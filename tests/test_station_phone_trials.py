import base64
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from gripper_station.phone import PhoneCamera
from gripper_station.evaluation import begin_trial, record_trial, trials, summary, csv_bytes
from gripper_station.studio import Studio
from test_studio import FakePipeline


class PhoneProtocolTests(unittest.TestCase):
    def setUp(self):
        self.phone = PhoneCamera.__new__(PhoneCamera)
        self.phone.studio = SimpleNamespace(camera_stop=threading.Event())
        self.phone.lock = threading.Lock()
        self.phone.pending = self.phone.latest = self.phone.identity = None

    def payload(self, size=(60,80), identity='rear-01'):
        challenge = self.phone.next()['challenge']
        buf = io.BytesIO(); Image.new('RGB', size).save(buf, format='JPEG')
        return {'challenge':challenge,'image_base64':base64.b64encode(buf.getvalue()).decode(),'camera_id':identity}

    def test_frame_challenge_is_single_use_and_carries_pre_exposure_time(self):
        before = time.monotonic(); data = self.payload()
        self.phone.receive(data)
        self.assertGreaterEqual(self.phone.latest[1], before)
        self.assertLessEqual(self.phone.latest[1], self.phone.latest[2])
        with self.assertRaises(ValueError): self.phone.receive(data)

    def test_expired_and_superseded_frames_rejected(self):
        data = self.payload(); self.phone.pending = (data['challenge'],time.monotonic()-4)
        with self.assertRaises(ValueError): self.phone.receive(data)
        data = self.payload(); self.phone.next()
        with self.assertRaises(ValueError): self.phone.receive(data)

    def test_camera_or_resolution_change_requires_reconnect(self):
        self.phone.receive(self.payload())
        for size, camera in [((80,60),'rear-01'),((60,80),'front-02')]:
            with self.assertRaises(ValueError): self.phone.receive(self.payload(size,camera))

    def test_stop_rejects_frames(self):
        data = self.payload(); self.phone.studio.camera_stop.set()
        with self.assertRaises(ValueError): self.phone.receive(data)
        with self.assertRaises(ValueError): self.phone.next()

    def test_non_jpeg_and_oversized_preview_rejected(self):
        data=self.payload();data['image_base64']=base64.b64encode(b'not a JPEG').decode()
        with self.assertRaises(ValueError): self.phone.receive(data)
        with self.assertRaises(ValueError): self.phone.receive(self.payload((2000,2000)))


class TrialTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.studio=Studio(output=self.tmp.name,pipeline_factory=FakePipeline)
        self.studio.inspect(Image.new('RGB',(300,200)), 'camera_capture')
        self.data={'session':'pilot','specimen':'P01-A','expected':1,'true_positive':1,
                   'motion_outcome':'not_attempted','surface_review':'correct',
                   'commanded_mm':20,'actual_mm':19,'stop_error_mm':-0.5}

    def tearDown(self):
        self.studio.close();self.tmp.cleanup()

    def test_persistence_exact_frame_duplicate_guard_and_signed_errors(self):
        begin_trial(self.studio)
        row=record_trial(self.studio,{**self.data,'motion_outcome':'failed'})
        self.assertEqual(row['travel_error_mm'],-1)
        self.assertTrue((self.studio.runs/row['run_id']/'source.png').is_file())
        with self.assertRaises(ValueError): record_trial(self.studio,self.data)
        result=summary(trials(self.studio))[0]
        self.assertEqual(result['motion_attempts'],1)
        self.assertEqual(result['motion_successes'],0)
        self.assertEqual(result['precision'],1)
        self.assertEqual(result['errors']['travel_error_mm']['mae'],1)
        self.assertIsNone(result['surface_iou'])

    def test_missed_detection_and_false_positive_counts(self):
        self.studio.state['inspection']['objects']=[]
        row=record_trial(self.studio,{**self.data,'true_positive':0})
        self.assertEqual((row['tp'],row['fn'],row['fp']),(0,1,0))
        self.assertEqual(summary([row])[0]['recall'],0)
        self.assertIsNone(summary([row])[0]['precision'])

    def test_invalid_counts_and_partial_measurements_rejected(self):
        for delta in [{'true_positive':2},{'expected':-1},{'expected':1.5},{'actual_mm':''}, {'actual_mm':float('nan')}]:
            with self.subTest(delta=delta),self.assertRaises(ValueError): record_trial(self.studio,{**self.data,**delta})

    def test_missing_measurements_and_different_modes_not_pooled(self):
        a=record_trial(self.studio,{**self.data,'commanded_mm':'','actual_mm':'','stop_error_mm':''})
        b={**a,'mode':'hardware'}
        self.assertEqual(len(summary([a,b])),2)
        self.assertEqual(summary([a])[0]['errors']['travel_error_mm']['n'],0)
        self.assertIsNone(summary([a])[0]['errors']['travel_error_mm']['rmse'])

    def test_csv_escapes_operator_formula(self):
        row=record_trial(self.studio,{**self.data,'notes':'=danger()'})
        self.assertIn("'=danger()",csv_bytes([row]).decode())

    def test_stale_phone_frame_cannot_be_held(self):
        self.studio.phone=SimpleNamespace(close=lambda:None)
        self.studio.state['camera']['connected']=True
        self.studio.camera_frame=Image.new('RGB',(10,10))
        self.studio.camera_frame_captured_at=time.monotonic()-10
        with self.assertRaises(ValueError):self.studio.capture()

    def test_motion_trial_keeps_initial_detection_evidence(self):
        begin_trial(self.studio)
        self.studio.state['inspection']['objects']=[]
        self.studio.state['inspection']['id']='after-move'
        row=record_trial(self.studio,{**self.data,'motion_outcome':'success'})
        self.assertEqual(row['predicted'],1)
        self.assertEqual(row['inspection_id'],'fake')
        self.assertNotEqual(row['baseline_run_id'],row['run_id'])

    def test_motion_outcome_requires_pre_move_baseline(self):
        with self.assertRaises(ValueError):record_trial(self.studio,{**self.data,'motion_outcome':'success'})


if __name__=='__main__':unittest.main()
