"""Field-test provenance and HTTP policies; no network binding or model download."""
from pathlib import Path
import base64
import csv
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import types
import unittest
import zipfile
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from capture_server import make_handler, profile_digest
from verify_capture_export import verify
from summarize_field_evaluation import summarise
from gripper_cv.coordinates import mask_geometry
import numpy as np


def jpeg(size=(64,48)):
    out=io.BytesIO();Image.new('RGB',size,'grey').save(out,format='JPEG');return out.getvalue()


PROFILE={'detector_sha256':'1'*64,'segmenter_sha256':'2'*64,'damage_model_sha256':'3'*64,
         'detector_confidence':.75,'segmentation_threshold':.5,'damage_threshold':1.0,
         'damage_threshold_source':'test fixture','implementation_sha256':'4'*64,
         'stages':['detection','contact_segmentation','surface_damage'],'model_folder':'fixture','device':'cpu'}
PID=profile_digest(PROFILE)


def inspection(raw,request_id='cap_test',size=(64,48)):
    w,h=size;hash_=hashlib.sha256(raw).hexdigest();mask=np.zeros((h,w),bool);mask[3:10,5:15]=True
    return {'request_id':request_id,'status':'ok','image_sha256':hash_,'width':w,'height':h,
        'image':{'sha256':hash_,'width_px':w,'height_px':h},'inspection_profile':PROFILE,'inspection_profile_id':PID,
        'model':{k:PROFILE[k] for k in ['detector_sha256','segmenter_sha256','damage_model_sha256','damage_threshold']},
        'settings':{k:PROFILE[k] for k in ['detector_confidence','segmentation_threshold']},
        'summary':{'pads':1,'stages':PROFILE['stages'],'surfaces_flagged':0,'surfaces_not_scored':0,'surfaces_within_normal':1,'verdict':'surfaces_ok'},
        'objects':[{'instance_id':1,'detection_score':.9,'detection_bbox_xyxy_px':[4,2,16,11],
                    'body':mask_geometry(mask),'contact_surface':mask_geometry(mask),
                    'surface_damage':{'status':'within_normal','score':.2,'threshold':1.0}}],
        'overlay_jpeg_base64':base64.b64encode(jpeg()).decode(),'inference_seconds':.02}


class MemorySocket:
    def __init__(self,data):self.data=data;self.output=bytearray()
    def makefile(self,*args):return io.BytesIO(self.data)
    def sendall(self,value):self.output.extend(value)
    def settimeout(self,*args):pass


def request(handler,method,path,body=None,token='test'):
    raw=json.dumps(body or {}).encode()
    header=f'{method} {path} HTTP/1.1\r\nHost: localhost\r\nAuthorization: Bearer {token}\r\nContent-Type: application/json\r\nContent-Length: {len(raw)}\r\nConnection: close\r\n\r\n'.encode()
    socket=MemorySocket(header+raw)
    handler(socket,('127.0.0.1',1234),types.SimpleNamespace())
    head,result=bytes(socket.output).split(b'\r\n\r\n',1)
    return int(head.split()[1]),json.loads(result)


class Inspector:
    profile=PROFILE;profile_id=PID
    def __init__(self):self.calls=0
    def __call__(self,image,raw_hash,request_id):
        self.calls+=1
        return {'status':'ok','image_sha256':raw_hash,'request_id':request_id,
                'width':image.width,'height':image.height,'inspection_profile_id':self.profile_id}


class FieldApiTests(unittest.TestCase):
    def setUp(self):
        self.inspector=Inspector()
        self.handler=make_handler(lambda image:[],'test',{'sha256':'old-detector'},{},self.inspector)
        self.raw=jpeg();self.payload={'request_id':'trial-1','image_base64':base64.b64encode(self.raw).decode()}
    def test_exact_saved_jpeg_hash_and_all_three_stage_health(self):
        status,r=request(self.handler,'POST','/inspect',self.payload)
        self.assertEqual(status,200);self.assertEqual(r['image_sha256'],hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(r['request_id'],'trial-1');self.assertEqual((r['width'],r['height']),(64,48))
        status,health=request(self.handler,'GET','/health')
        self.assertTrue(health['field_inspection_ready']);self.assertEqual(health['inspection_profile_id'],PID)
    def test_profile_change_rejected_before_inference(self):
        status,r=request(self.handler,'POST','/inspect',{**self.payload,'expected_profile_id':'f'*64})
        self.assertEqual(status,409);self.assertEqual(self.inspector.calls,0)
        self.assertIn('changed',r['error'])
    def test_auth_and_old_detector_server_are_not_successful_inspections(self):
        self.assertEqual(request(self.handler,'POST','/inspect',self.payload,token='bad')[0],401)
        old=make_handler(lambda image:[],'test',{}, {})
        status,r=request(old,'POST','/inspect',self.payload)
        self.assertEqual(status,503);self.assertIn('Start_field_test_server',r['error'])
        status,r=request(self.handler,'POST','/predict',self.payload)
        self.assertEqual(status,200);self.assertEqual(r['predictions'],[])
    def test_full_native_frame_keeps_dimensions(self):
        raw=jpeg((3000,4000));status,r=request(self.handler,'POST','/inspect',{'request_id':'large','image_base64':base64.b64encode(raw).decode(),'expected_profile_id':PID})
        self.assertEqual(status,200);self.assertEqual((r['width'],r['height']),(3000,4000))
    def test_integral_float_profile_roundtrip_and_threshold_change(self):
        self.assertEqual(profile_digest({**PROFILE,'damage_threshold':1}),PID)
        self.assertNotEqual(profile_digest({**PROFILE,'detector_confidence':.8}),PID)


def export_fixture(path,tamper=None):
    raw=jpeg();hash_=hashlib.sha256(raw).hexdigest()
    sid='field_00000000-0000-0000-0000-000000000000'
    session={'session_id':sid,'target_trials':3,'setup_notes':'Phone fixed above belt','inspection_profile_id':PID,'inspection_profile':PROFILE}
    entries={'evaluation_sessions.json':json.dumps([session]).encode()};manifest=[]
    for i,status in [(1,'ok'),(2,'unavailable'),(3,'ok')]:
        cid='cap_trial'+str(i)
        m={'capture_id':cid,'collection_role':'field_evaluation','evaluation_session_id':sid,'evaluation_session':session,
           'trial_index':i,'width':64,'height':48,'image_path':'images/'+cid+'.jpg','image_sha256':hash_,
           'actual_items':[{'specimen_id':'PLA-P01-A','pad_id':'P01','material':'PLA','condition':'intact'}],
           'actual_target_count':1,'actual_items_confirmed':True,'annotation_status':'unlabelled',
           'prediction_status':'not_requested','outcome':'not_evaluated','inspection_status':status,
           'inclusion':'exclude' if i==3 else 'include','exclusion_reason':'blurred' if i==3 else '',
           'stage_review':{'detection':'correct' if status=='ok' else 'not_evaluated','segmentation':'good' if status=='ok' else 'not_evaluated','damage':'correct' if status=='ok' else 'not_evaluated'}}
        entries[m['image_path']]=raw
        if status=='ok':
            r=inspection(raw,cid);shown=base64.b64decode(r.pop('overlay_jpeg_base64'))
            r['overlay_sha256']=hashlib.sha256(shown).hexdigest()
            m['inspection_path']='inspections/'+cid+'.json';m['overlay_path']='overlays/'+cid+'.jpg'
            if i==1 and tamper=='source':r['image_sha256']='0'*64
            if i==1 and tamper=='profile':r['inspection_profile_id']='0'*64
            if i==1 and tamper=='mask':r['objects'][0]['body']['mask_rle']['counts']=[1]
            if i==1 and tamper=='threshold':r['settings']['detector_confidence']=.1
            encoded=json.dumps(r).encode();m['inspection_sha256']=hashlib.sha256(encoded).hexdigest();m['overlay_sha256']=r['overlay_sha256']
            m['inspection_profile_id']=PID;m['inspection_summary']=r['summary']
            entries[m['inspection_path']]=encoded;entries[m['overlay_path']]=shown
        if i==3 and tamper=='missing_trial':continue
        meta='metadata/'+cid+'.json';entries[meta]=json.dumps(m).encode()
        manifest.append(dict(capture_id=cid,image_path=m['image_path'],image_sha256=hash_,metadata_path=meta))
    if tamper=='missing_trial':entries.pop('images/cap_trial3.jpg')
    index=io.StringIO();writer=csv.DictWriter(index,fieldnames=list(manifest[0]));writer.writeheader();writer.writerows(manifest)
    entries['manifest.csv']=index.getvalue().encode()
    with zipfile.ZipFile(path,'w') as z:
        for name,value in entries.items():z.writestr(name,value)


class FieldExportTests(unittest.TestCase):
    def test_originals_masks_profiles_and_failed_excluded_trials_survive(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'field.zip';export_fixture(path)
            result=verify(path);self.assertEqual(result['field_test_captures'],3);self.assertEqual(result['field_test_inspected'],2)
            summary,trials=summarise(path)
            self.assertEqual(summary['attempted_photo_trials'],3);self.assertEqual(summary['unique_physical_specimens'],1)
            self.assertEqual(summary['excluded_but_preserved'],1);self.assertEqual(summary['unscored_trials'],1)
            self.assertIsNone(trials[1]['detected_pads']);self.assertIsNone(summary['quantitative_segmentation_IoU'])
            self.assertEqual(summary['included_visual_ratings']['detection'],{'correct':1,'not_evaluated':1})
    def test_wrong_photo_changed_model_or_corrupt_masks_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            for kind in ['source','profile','mask','threshold']:
                with self.subTest(kind=kind):
                    path=Path(d)/(kind+'.zip');export_fixture(path,kind)
                    with self.assertRaises(ValueError):verify(path)


if __name__=='__main__':unittest.main()
