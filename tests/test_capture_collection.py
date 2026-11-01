from pathlib import Path
import base64, collections, csv, hashlib, http.client, importlib.util, io, json, tempfile, threading, unittest, zipfile
from http.server import ThreadingHTTPServer
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/f'{name}.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
plan_module=load('build_capture_plan');api=load('capture_server')

class CapturePlanTests(unittest.TestCase):
    def test_complete_balanced_reproducible_plan(self):
        p=plan_module.build_plan();self.assertEqual(p,plan_module.build_plan())
        self.assertEqual(len(p['tasks']),200)
        self.assertEqual(collections.Counter(t['kind'] for t in p['tasks']),p['counts'])
        self.assertEqual(collections.Counter(t['background'] for t in p['tasks']),{f'B{i}':50 for i in range(1,5)})
        singles=collections.Counter((t['background'],t['items'][0]['material'],t['items'][0]['pad_id']) for t in p['tasks'] if t['kind']=='single')
        self.assertEqual(len(singles),120);self.assertEqual(set(singles.values()),{1})
        self.assertEqual(len({t['task_id'] for t in p['tasks']}),200)
        for t in p['tasks']:
            self.assertFalse(t['requires_failure']);self.assertEqual(t['expected_target_count'],len(t['items']))
            self.assertEqual(len({i['specimen_id'] for i in t['items']}),len(t['items']))
    def test_committed_plan_matches_generator(self):
        p=ROOT/'android/app/src/main/assets/capture_plan.json'
        self.assertEqual(json.loads(p.read_text()),plan_module.build_plan())

class SceneGuideTests(unittest.TestCase):
    def test_all_tasks_have_unclipped_matching_guides(self):
        p=plan_module.build_plan();manifest=json.loads((ROOT/'android/app/src/main/assets/scene_guides.json').read_text());guides=manifest['tasks']
        self.assertEqual(set(guides),{t['task_id'] for t in p['tasks']});self.assertEqual(manifest['plan_sha256'],p['plan_sha256'])
        for task in p['tasks']:
            guide=guides[task['task_id']];targets=[i for i in guide['items'] if i['role']=='target'];self.assertEqual([(i['pad_id'],i['material']) for i in targets],[(i['pad_id'],i['material']) for i in task['items']]);self.assertTrue(guide['guide_only']);self.assertFalse(guide['measured_pose'])
            r=guide['rect'];self.assertEqual(r['width']*4,r['height']*3)
            with Image.open(ROOT/'android/app/src/main/assets'/guide['asset']) as image:self.assertEqual(image.size,(r['atlas_width'],r['atlas_height']))
            for i in guide['items']:
                for u,v in i['outline_uv']:self.assertTrue(0<u<1 and 0<v<1)

class CaptureApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.calls=[]
        def model(image):
            cls.calls.append(image.size)
            return [{'bbox_xyxy':[1.,2.,10.,12.],'confidence':0.6,'class_id':0,'class_name':'target_fingertip'}]
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),api.make_handler(model,'test-token',{'sha256':'test-model'}, {'imgsz':768}))
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,path,payload,token='test-token'):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        c.request('POST',path,json.dumps(payload),{'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        r=c.getresponse();result=(r.status,json.loads(r.read()));c.close();return result
    def test_exact_image_hash_dimensions_predictions_and_provenance(self):
        b=io.BytesIO();Image.new('RGB',(64,48),(120,140,160)).save(b,format='JPEG');raw=b.getvalue()
        status,r=self.request('/predict',{'request_id':'frame-1','image_base64':'data:image/jpeg;base64,'+base64.b64encode(raw).decode()})
        self.assertEqual(status,200);self.assertEqual(r['image_sha256'],hashlib.sha256(raw).hexdigest())
        self.assertEqual((r['width'],r['height']),(64,48));self.assertEqual(r['request_id'],'frame-1')
        self.assertEqual(r['annotation_status'],'unlabelled');self.assertEqual(r['model']['sha256'],'test-model')
        self.assertEqual(r['predictions'][0]['bbox_xyxy'],[1.,2.,10.,12.])
    def test_full_12mp_portrait_frame_is_not_resized_by_api(self):
        b=io.BytesIO();Image.new('RGB',(3000,4000),(120,140,160)).save(b,format='JPEG');raw=b.getvalue()
        status,r=self.request('/predict',{'request_id':'12mp','image_base64':base64.b64encode(raw).decode()})
        self.assertEqual(status,200);self.assertEqual((r['width'],r['height']),(3000,4000));self.assertEqual(r['image_sha256'],hashlib.sha256(raw).hexdigest())
    def test_unauthorised_request_does_not_reach_detector(self):
        n=len(self.calls);status,_=self.request('/predict',{},token='wrong');self.assertEqual(status,401);self.assertEqual(len(self.calls),n)
    def test_invalid_image_and_missing_request_id_rejected(self):
        self.assertEqual(self.request('/predict',{'request_id':'x','image_base64':'not a jpeg'})[0],400)
        self.assertEqual(self.request('/predict',{})[0],400)

class ExportTests(unittest.TestCase):
    def fixture(self,path,prediction_hash=None):
        b=io.BytesIO();Image.new('RGB',(64,48),'grey').save(b,format='JPEG');raw=b.getvalue();h=hashlib.sha256(raw).hexdigest()
        m={'capture_id':'cap_test','image_path':'images/cap_test.jpg','image_sha256':h,'annotation_status':'unlabelled','width':64,'height':48,'prediction_status':'ok','outcome':'success','actual_items':[{'material':'PLA'}],'actual_target_count':1,'prediction':{'image_sha256':prediction_hash or h,'width':64,'height':48,'model':{'sha256':'fixture'},'predictions':[{'bbox_xyxy':[1,2,10,12],'confidence':0.7}]}}
        index=io.StringIO();w=csv.DictWriter(index,fieldnames=['capture_id','image_path','image_sha256','metadata_path']);w.writeheader();w.writerow({'capture_id':'cap_test','image_path':m['image_path'],'image_sha256':h,'metadata_path':'metadata/cap_test.json'})
        with zipfile.ZipFile(path,'w') as z:
            z.writestr(m['image_path'],raw);z.writestr('metadata/cap_test.json',json.dumps(m));z.writestr('manifest.csv',index.getvalue())
    def test_export_readable_and_wrong_frame_rejected(self):
        verifier=load('verify_capture_export')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'valid.zip';self.fixture(p)
            self.assertEqual(verifier.verify(p)['verified_captures'],1)
            p=Path(d)/'bad.zip';self.fixture(p,'wrong-frame')
            with self.assertRaisesRegex(ValueError,'Wrong prediction frame'):verifier.verify(p)

if __name__=='__main__':unittest.main()
