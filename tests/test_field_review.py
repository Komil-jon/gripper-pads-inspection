import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
import threading
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from gripper_station.field_review import FieldReview, match, polygon_mask


def fixture_store(folder):
    store=FieldReview(folder);batch='field_'+'a'*20;p=store.root/batch;p.mkdir();(p/'history').mkdir()
    def mask():return {'size':[10,10],'order':'F','counts':[11,8,2,8,2,8,2,8,2,8,2,8,2,8,2,8,11]}
    # 8x8 body occupies [1,1]..[8,8].
    geometry={'mask_rle':mask(),'area_px':64}
    obj={'detection_bbox_xyxy_px':[1,1,9,9],'detection_score':.8,'body':geometry,'contact_surface':geometry,
         'surface_damage':{'status':'check','score':3.0}}
    inspection={'objects':[obj], 'model':{'damage_threshold':2.8},'inference_seconds':.2}
    m={'capture_id':'cap_one','trial_index':1,'inspection_status':'ok','inspection_path':'inspections/one.json',
       'image_path':'images/one.jpg','actual_target_count':1,'actual_items':[{'specimen_id':'A','condition':'unknown','material':'PLA'}],
       'width':10,'height':10,'inclusion':'include'}
    (p/'index.json').write_text(json.dumps({'batch':{'batch_id':batch,'sha256':'a'*64,'trials':1},'sessions':[{'inspection_profile':{'detector_sha256':'b'*64}}],'metadata':[m]}))
    (p/'review.json').write_text(json.dumps({'source_sha256':'a'*64,'revision':0,'declaration':None,'captures':{}}))
    with zipfile.ZipFile(p/'original.zip','w') as z:z.writestr('inspections/one.json',json.dumps(inspection))
    return store,batch


class FieldReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.store,self.batch=fixture_store(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def test_prediction_is_not_its_own_reference(self):
        s=self.store.summary(self.batch)
        self.assertIsNone(s['reference_metrics']['precision']);self.assertIsNone(s['reference_metrics']['body_iou_mean'])
        self.assertEqual(s['reference_metrics']['reviewed_images'],0)
    def test_post_capture_condition_declaration_keeps_original_unknown(self):
        self.store.save(self.batch,{'expected_revision':0,'declaration':{'condition':'intact','note':'Owner confirmed on 24 November 2026'}})
        s=self.store.summary(self.batch);self.assertEqual(s['intact_false_alarm_rate'],1)
        self.assertEqual(self.store.capture(self.batch,'cap_one')['metadata']['actual_items'][0]['condition'],'unknown')
        self.assertTrue((self.store.folder(self.batch)/'history/review_000001.json').is_file())
    def test_checked_independent_labels_enable_metrics(self):
        obj={'bbox_xyxy':[1,1,9,9],'body_polygons':[[[1,1],[8,1],[8,8],[1,8]]],
             'contact_polygons':[[[1,1],[8,1],[8,8],[1,8]]],'body_reviewed':True,'contact_reviewed':True}
        self.store.save(self.batch,{'expected_revision':0,'capture_id':'cap_one','review':{'condition':'intact','boxes_reviewed':True,'objects':[obj]}})
        s=self.store.summary(self.batch)['reference_metrics']
        self.assertEqual(s['tp'],1);self.assertEqual(s['recall'],1);self.assertEqual(s['body_iou_mean'],1)
        self.assertEqual(s['contact_iou_mean'],1)
        with self.assertRaisesRegex(ValueError,'changed'):
            self.store.save(self.batch,{'expected_revision':0,'declaration':{'condition':'intact','note':'stale'}})
    def test_draft_references_never_count_as_checked(self):
        self.store.save(self.batch,{'expected_revision':0,'capture_id':'cap_one','review':{'boxes_reviewed':False,'objects':[{'bbox_xyxy':[1,1,9,9]}]}})
        self.assertEqual(self.store.summary(self.batch)['reference_metrics']['reviewed_images'],0)
    def test_matching_counts_duplicates_as_false_positives(self):
        predictions=[{'detection_bbox_xyxy_px':[1,1,9,9]}]*2
        pairs,fp,fn=match(predictions,[{'bbox_xyxy':[1,1,9,9]}]);self.assertEqual((len(pairs),fp,fn),(1,1,0))
    def test_invalid_geometries_or_flags_rejected(self):
        m=self.store.metadata(self.batch,'cap_one')
        for value in [{'objects':[{'bbox_xyxy':[-1,0,4,4]}]}, {'objects':[{'bbox_xyxy':[1,1,9,9],'body_reviewed':True}]},
                      {'objects':[],'boxes_reviewed':'yes'}, {'objects':[{'bbox_xyxy':[1,1,float('nan'),9]}]}]:
            with self.subTest(value=value),self.assertRaises(ValueError):self.store.validate_review(value,m)
    def test_reference_import_bound_to_exact_original(self):
        with self.assertRaisesRegex(ValueError,'another ZIP'):
            self.store.import_reviews(self.batch,{'source_sha256':'wrong','captures':{}},0)
    def test_unsafe_zip_rejected_before_extraction(self):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:z.writestr('../escape','x')
        with self.assertRaisesRegex(ValueError,'Unsafe'):self.store.import_zip(out.getvalue())
        self.assertFalse((Path(self.temp.name).parent/'escape').exists())
    def test_sweep_refuses_a_different_checkpoint(self):
        with self.assertRaisesRegex(ValueError,'hash differs'):self.store.sweep(self.batch,lambda *_:[],'c'*64)
    def test_export_preserves_review_state_and_does_not_invent_accuracy(self):
        with zipfile.ZipFile(io.BytesIO(self.store.export(self.batch))) as z:
            self.assertIn('field_trials.csv',z.namelist());s=json.loads(z.read('field_summary.json'))
            self.assertIsNone(s['reference_metrics']['recall'])

    def test_polygon_cutout_removes_hole(self):
        outer=[[[0,0],[9,0],[9,9],[0,9]]];hole=[[[3,3],[6,3],[6,6],[3,6]]]
        mask=polygon_mask(outer,[10,10],hole);self.assertEqual(mask.sum(),84);self.assertFalse(mask[4,4])

    def test_completed_sweeps_keep_prior_experiments_and_original_bytes(self):
        from PIL import Image
        folder=self.store.folder(self.batch);image=io.BytesIO();Image.new('RGB',(10,10)).save(image,format='JPEG')
        with zipfile.ZipFile(folder/'original.zip','a') as z:z.writestr('images/one.jpg',image.getvalue())
        before=(folder/'original.zip').read_bytes()
        for score in (.8,.9):
            self.store.sweep(self.batch,lambda *_:[{'detection_bbox_xyxy_px':[1,1,9,9],'detection_score':score}],'b'*64,{'imgsz':1280})
        self.assertEqual(len(list((folder/'experiments').glob('*.json'))),2)
        self.assertEqual((folder/'original.zip').read_bytes(),before)
        self.assertEqual(self.store.sweep_summary(self.batch)['runtime']['imgsz'],1280)


class FieldReviewHttpTests(unittest.TestCase):
    def setUp(self):
        from gripper_station.studio import Studio
        from gripper_station.httpd import create_server
        self.temp=tempfile.TemporaryDirectory();self.studio=Studio(output=Path(self.temp.name)/'studio')
        self.server=create_server(self.studio,0);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base='http://127.0.0.1:'+str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.studio.close();self.thread.join();self.temp.cleanup()
    def request(self,path,body=None,token=True):
        raw=body if isinstance(body,bytes) else json.dumps(body).encode() if body is not None else None
        req=Request(self.base+path,data=raw,headers={'X-Station-Token':self.studio.token if token else 'bad'})
        try:
            with urlopen(req) as r:return r.status,r.read()
        except HTTPError as e:return e.code,e.read()
    def test_import_assets_export_and_auth(self):
        from test_field_evaluation import export_fixture
        path=Path(self.temp.name)/'field.zip';export_fixture(path)
        original=path.read_bytes();self.assertEqual(self.request('/api/field-tests/import',original,False)[0],403)
        status,raw=self.request('/api/field-tests/import',original);self.assertEqual(status,200,raw)
        summary=json.loads(raw);batch=summary['batch']['batch_id'];self.assertEqual(summary['batch']['trials'],3)
        self.assertEqual((self.studio.field_tests.folder(batch)/'original.zip').read_bytes(),original)
        status,image=self.request('/api/field-tests/'+batch+'/captures/cap_trial1/image');self.assertEqual(status,200);self.assertTrue(image.startswith(b'\xff\xd8'))
        status,inspection=self.request('/api/field-tests/'+batch+'/captures/cap_trial1/inspection');self.assertEqual(status,200)
        self.assertEqual(len(json.loads(inspection)['objects']),1)
        self.assertEqual(self.request('/api/field-tests/'+batch+'/captures/missing/image')[0],404)
        status,data=self.request('/api/field-tests/'+batch+'/export.zip');self.assertEqual(status,200)
        with zipfile.ZipFile(io.BytesIO(data)) as z:self.assertIn('reference_reviews.json',z.namelist())
        self.assertEqual(json.loads(self.request('/api/field-tests/'+batch+'/sweep')[1]),{'available':False})
    def test_frontend_module_is_served_and_panel_ids_are_unique(self):
        status,page=self.request('/');self.assertEqual(status,200);html=page.decode()
        self.assertIn('panel-field-tests',html);self.assertIn('/field-tests.js',html)
        ids=re.findall(r'id="([^"]+)"',html);self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(self.request('/field-tests.js')[0],200)
    def test_corrupt_zip_returns_an_error_without_partial_batch(self):
        status,raw=self.request('/api/field-tests/import',b'not-a-zip');self.assertEqual(status,400,raw)
        self.assertEqual(self.studio.field_tests.list(),[])


if __name__=='__main__':unittest.main()
