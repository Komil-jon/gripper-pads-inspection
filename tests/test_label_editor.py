import copy, importlib.util, io, json
from pathlib import Path
import tempfile, unittest, zipfile
import numpy as np
from PIL import Image

spec=importlib.util.spec_from_file_location('label_editor_server',Path(__file__).resolve().parents[1]/'tools/label_editor/server.py')
editor=importlib.util.module_from_spec(spec);spec.loader.exec_module(editor)

class EditorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'original';self.edits=Path(self.tmp.name)/'edits'
        for folder in ['images','all_components','target_instances','contact_instances','metadata']:(self.root/folder).mkdir(parents=True)
        Image.new('RGB',(24,16),'gray').save(self.root/'images/real_0001.jpg')
        allmap=np.zeros((16,24),np.uint8);allmap[2:14,3:16]=1;allmap[3:9,18:23]=2
        contact=np.zeros_like(allmap);contact[4:12,5:14]=1;contact[6:8,7:9]=0
        Image.fromarray(allmap).save(self.root/'all_components/real_0001.png');Image.fromarray(np.where(allmap==1,allmap,0).astype('uint8')).save(self.root/'target_instances/real_0001.png');Image.fromarray(contact).save(self.root/'contact_instances/real_0001.png')
        (self.root/'metadata/real_0001.json').write_text(json.dumps({'objects':[{'instance_id':1,'kind':'target_fingertip'},{'instance_id':2,'kind':'hardware'}]}))
        (self.root/'annotations_coco.json').write_text(json.dumps({'info':{},'images':[{'id':10001,'file_name':'images/real_0001.jpg','width':24,'height':16,'split':'test_real'}],'annotations':[],'categories':[{'id':1,'name':'target_fingertip'},{'id':2,'name':'contact_surface'}]}))
        self.store=editor.Store(self.root,self.edits)
    def tearDown(self):self.tmp.cleanup()
    def test_durable_save_approval_conflict_and_originals(self):
        original=(self.root/'contact_instances/real_0001.png').read_bytes();r=self.store.load('real_0001');r['status']='approved'
        with self.assertRaises(ValueError):self.store.save('real_0001',r)
        for o in r['objects']:o['reviewed']=True
        result=self.store.save('real_0001',r);self.assertEqual(result['revision'],1)
        with self.assertRaises(RuntimeError):self.store.save('real_0001',r)
        reopened=editor.Store(self.root,self.edits).load('real_0001');self.assertEqual(reopened['status'],'approved')
        self.assertEqual((self.root/'contact_instances/real_0001.png').read_bytes(),original)
    def test_contact_outside_body_and_wrong_image_rejected(self):
        r=self.store.load('real_0001');mask=editor.decode(r['contact_png'],(16,24));mask[0,0]=1;r['contact_png']=editor.encode(mask)
        with self.assertRaises(ValueError):self.store.save('real_0001',r)
        r=self.store.load('real_0001');r['all_png']=editor.encode(np.zeros((10,10),np.uint8))
        with self.assertRaises(ValueError):self.store.save('real_0001',r)
    def test_export_keeps_ids_holes_splits_images_and_coco_in_sync(self):
        r=self.store.load('real_0001');r['status']='approved'
        for o in r['objects']:o['reviewed']=True
        self.store.save('real_0001',r)
        with zipfile.ZipFile(io.BytesIO(self.store.export())) as z:
            prefix='real_v1_reviewed/';coco=json.loads(z.read(prefix+'annotations_coco.json'))
            self.assertEqual(coco['images'][0]['split'],'test_real');self.assertEqual(coco['images'][0]['annotation_status'],'approved')
            self.assertEqual(z.read(prefix+'images/real_0001.jpg'),(self.root/'images/real_0001.jpg').read_bytes())
            for ann in coco['annotations']:
                counts=ann['segmentation']['counts'];flat=np.concatenate([np.full(n,i%2,np.uint8) for i,n in enumerate(counts)])
                mask=flat.reshape((16,24),order='F');name='target_instances' if ann['category_id']==1 else 'contact_instances'
                expected=np.array(Image.open(io.BytesIO(z.read(prefix+name+'/real_0001.png'))))==ann['instance_id']
                np.testing.assert_array_equal(mask,expected);self.assertEqual(int(mask.sum()),ann['area']);self.assertTrue(ann['independently_human_verified'])
    def test_edits_cannot_mix_datasets(self):
        coco=json.loads((self.root/'annotations_coco.json').read_text());coco['info']['changed']=True;(self.root/'annotations_coco.json').write_text(json.dumps(coco))
        with self.assertRaises(ValueError):editor.Store(self.root,self.edits)

if __name__=='__main__':unittest.main()
