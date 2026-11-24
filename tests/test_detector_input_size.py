from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import torch
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
from gripper_cv.inference import PadInspector
from gripper_cv.pipeline import InspectionPipeline
from capture_server import FieldInspector


class DetectorInputSizeTests(unittest.TestCase):
    def test_invalid_size_rejected_before_checkpoint_loading(self):
        for value in (0,257,4096,True,768.0):
            with self.subTest(value=value),self.assertRaises(ValueError):PadInspector('not-needed.pt',imgsz=value)
    def test_detector_receives_requested_size(self):
        calls=[]
        class Detector:
            def predict(self,**kwargs):
                calls.append(kwargs)
                return [SimpleNamespace(boxes=SimpleNamespace(xyxy=torch.empty((0,4)),conf=torch.empty(0)))]
        inspector=object.__new__(PadInspector);inspector.detector=Detector();inspector.device=torch.device('cpu');inspector.conf=.75;inspector.imgsz=1280
        self.assertEqual(inspector.predict(Image.new('RGB',(64,48))),[])
        self.assertEqual(calls[0]['imgsz'],1280);self.assertEqual(calls[0]['conf'],.75)
    def test_size_is_recorded_and_changes_frozen_profile(self):
        p=object.__new__(InspectionPipeline);p.inspector=SimpleNamespace(conf=.75,imgsz=1280);p.device=torch.device('cpu');p.threshold=.5;p.damage=None
        p.choice=SimpleNamespace(folder=Path('v3'),run_id='test',detector=Path('detector.pt'),segmenter=Path('unet.pt'),damage=Path('damage.pt'))
        p._sha=lambda path:'a'*64
        record=p.record(Image.new('RGB',(64,48)),[])
        self.assertEqual(record['settings']['detector_image_size'],1280)
        p.damage=SimpleNamespace(threshold=2.8,info={'threshold_source':'test'})
        first=FieldInspector(p);self.assertEqual(first.profile['detector_image_size'],1280)
        p.inspector.imgsz=768;second=FieldInspector(p)
        self.assertNotEqual(first.profile_id,second.profile_id)


if __name__=='__main__':unittest.main()
