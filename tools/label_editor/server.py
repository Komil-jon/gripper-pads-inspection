"""Local-only gripper label editor. Originals are never changed."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timezone
import argparse, base64, copy, hashlib, io, json, os, secrets, sys, tempfile, threading, webbrowser, zipfile
import numpy as np
from PIL import Image


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w') as f: json.dump(value, f)
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)


def png_bytes(array):
    stream=io.BytesIO(); Image.fromarray(array.astype('uint8')).save(stream,format='PNG');return stream.getvalue()


def encode(array):return base64.b64encode(png_bytes(array)).decode()


def decode(value, shape):
    raw=base64.b64decode(value,validate=True)
    if len(raw)>8_000_000: raise ValueError('Mask file is too large')
    with Image.open(io.BytesIO(raw)) as image:
        if image.size != (shape[1],shape[0]):raise ValueError('Mask dimensions do not match source')
        if image.mode not in ('L','RGB','RGBA'):raise ValueError('Expected grayscale or RGB mask')
        array=np.array(image)
        if array.ndim==3:
            if np.any(array[:,:,0]!=array[:,:,1]) or np.any(array[:,:,0]!=array[:,:,2]):raise ValueError('Mask must encode IDs in grayscale')
            array=array[:,:,0]
        return array.astype('uint8')


def annotation(mask, image_id, iid, category, ann_id, reviewed):
    ys,xs=np.nonzero(mask)
    if not len(xs):return None
    flat=mask.astype('uint8').ravel(order='F');edges=np.flatnonzero(np.diff(np.r_[0,flat,0]));runs=np.diff(np.r_[0,edges,len(flat)])
    return {'id':ann_id,'image_id':image_id,'instance_id':iid,'category_id':category,
            'segmentation':{'size':list(mask.shape),'counts':runs.astype(int).tolist()},
            'bbox':[int(xs.min()),int(ys.min()),int(xs.max()-xs.min()+1),int(ys.max()-ys.min()+1)],
            'area':int(mask.sum()),'iscrowd':0,'annotation_method':'manual_review_editor',
            'independently_human_verified':bool(reviewed)}


class Store:
    def __init__(self, dataset, edits, tag=None):
        self.root=Path(dataset).resolve();self.edits=Path(edits).resolve();self.lock=threading.Lock()
        self.coco=json.loads((self.root/'annotations_coco.json').read_text())
        self.images={Path(i['file_name']).stem:i for i in self.coco['images']}
        self.tag=tag or dataset_tag(self.root)
        self.fingerprint=hashlib.sha256((self.root/'annotations_coco.json').read_bytes()).hexdigest()
        self.edits.mkdir(parents=True,exist_ok=True)
        marker=self.edits/'dataset.json'
        if marker.exists() and json.loads(marker.read_text())['sha256']!=self.fingerprint:
            raise ValueError('This edits folder belongs to a different dataset. Select a new --edits folder.')
        atomic_json(marker,{'sha256':self.fingerprint,'dataset':str(self.root)})

    def original(self, stem):
        im=self.images[stem];meta=json.loads((self.root/'metadata'/f'{stem}.json').read_text())
        objects=[{'instance_id':o['instance_id'],'kind':o['kind'],'reviewed':False} for o in meta['objects']]
        return {'stem':stem,'width':im['width'],'height':im['height'],'split':im['split'],
                'objects':objects,'status':'unreviewed','note':'','revision':0,
                'all_png':base64.b64encode((self.root/'all_components'/f'{stem}.png').read_bytes()).decode(),
                'contact_png':base64.b64encode((self.root/'contact_instances'/f'{stem}.png').read_bytes()).decode(),
                'draft_warning':meta.get('review_reason')}

    def load(self, stem):
        if stem not in self.images:raise ValueError('Unknown image')
        path=self.edits/(stem+'.json')
        return json.loads(path.read_text()) if path.exists() else self.original(stem)

    def save(self, stem, value):
        with self.lock:
            current=self.load(stem);im=self.images[stem];shape=(im['height'],im['width'])
            if value.get('revision')!=current['revision']:raise RuntimeError('Another tab changed this image. Reload before editing; your unsaved change has not overwritten it.')
            objects=value.get('objects',[]);ids=[o['instance_id'] for o in objects]
            if len(ids)!=len(set(ids)) or any(type(i)!=int or not 1<=i<=255 for i in ids):raise ValueError('Invalid instance IDs')
            for o in objects:
                if o.get('kind') not in ('target_fingertip','hardware'):raise ValueError('Invalid object kind')
                o['reviewed']=bool(o.get('reviewed',False))
            allmap=decode(value['all_png'],shape);contact=decode(value['contact_png'],shape)
            if not set(np.unique(allmap)).issubset({0,*ids}):raise ValueError('Mask contains an unknown instance')
            targets={o['instance_id'] for o in objects if o['kind']=='target_fingertip'}
            if np.any((contact>0)&((contact!=allmap)|~np.isin(contact,list(targets)))):raise ValueError('Contact pixels must lie inside their target pad body')
            status=value.get('status','unreviewed')
            if status not in ('unreviewed','approved','needs_review'):raise ValueError('Invalid review status')
            if status=='approved' and not all(o['reviewed'] for o in objects):raise ValueError('Approve every object before approving image')
            if any(o['reviewed'] and not np.any(allmap==o['instance_id']) for o in objects):raise ValueError('A checked object has no body pixels. Draw its body or delete the empty object.')
            record={**self.original(stem),'objects':objects,'status':status,'note':str(value.get('note',''))[:4000],
                    'revision':current['revision']+1,'all_png':encode(allmap),'contact_png':encode(contact),
                    'updated_at':datetime.now(timezone.utc).isoformat()}
            atomic_json(self.edits/(stem+'.json'),record)
            return {'revision':record['revision'],'status':status}

    def index(self):
        result=[]
        for stem,im in self.images.items():
            r=self.load(stem)
            result.append({'stem':stem,'split':im['split'],'status':r['status'],'objects':len(r['objects']),
                           'reviewed':sum(o['reviewed'] for o in r['objects']),'warning':r.get('draft_warning')})
        return {'images':result,'fingerprint':self.fingerprint,'edits_folder':str(self.edits),'export_name':f'Gripper_{self.tag}_reviewed.zip'}

    def export(self):
        # Freeze all revisions while building a consistent archive snapshot.
        with self.lock:
            states={stem:self.load(stem) for stem in self.images}
        coco=copy.deepcopy(self.coco);coco['annotations']=[]
        coco['info']['label_quality']='Mixed review states; consult review_manifest.json and per-image annotation_status. Original splits preserved.'
        report={'dataset_sha256':self.fingerprint,'exported_at':datetime.now(timezone.utc).isoformat(),'images':[]}
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            for im in coco['images']:
                stem=Path(im['file_name']).stem;r=states[stem];shape=(im['height'],im['width'])
                allmap=decode(r['all_png'],shape);contact=decode(r['contact_png'],shape)
                targets=[o['instance_id'] for o in r['objects'] if o['kind']=='target_fingertip']
                body=np.where(np.isin(allmap,targets),allmap,0).astype('uint8')
                im['annotation_status']=r['status'];im['human_reviewed']=r['status']=='approved'
                for o in r['objects']:
                    if o['kind']!='target_fingertip':continue
                    for cat,mask in [(1,body==o['instance_id']),(2,contact==o['instance_id'])]:
                        ann=annotation(mask,im['id'],o['instance_id'],cat,len(coco['annotations'])+1,o['reviewed'])
                        if ann:coco['annotations'].append(ann)
                meta={'scene_id':stem,'objects':[{**o,'body_pixels':int((allmap==o['instance_id']).sum()),'contact_pixels':int((contact==o['instance_id']).sum()),'contact_visibility':'visible' if (contact==o['instance_id']).any() else 'not_visible','contact_polygon':[]} for o in r['objects']],
                      'annotation_status':r['status'],'note':r['note'],'original_split_preserved':im['split']}
                prefix=f'{self.tag}_reviewed/'
                z.writestr(prefix+im['file_name'],(self.root/im['file_name']).read_bytes())
                z.writestr(prefix+f'all_components/{stem}.png',png_bytes(allmap))
                z.writestr(prefix+f'target_instances/{stem}.png',png_bytes(body))
                z.writestr(prefix+f'contact_instances/{stem}.png',png_bytes(contact))
                z.writestr(prefix+f'metadata/{stem}.json',json.dumps(meta,indent=2))
                report['images'].append({'stem':stem,'status':r['status'],'revision':r['revision'],'note':r['note'],'split':im['split']})
            z.writestr(f'{self.tag}_reviewed/annotations_coco.json',json.dumps(coco))
            z.writestr(f'{self.tag}_reviewed/review_manifest.json',json.dumps(report,indent=2))
            for name in ['source_manifest.json','train_real.txt','val_real.txt','test_real.txt','test_real_v2.txt','review_only.txt']:
                if (self.root/name).exists():z.writestr(f'{self.tag}_reviewed/'+name,(self.root/name).read_bytes())
        return out.getvalue()


def make_handler(store):
    static=Path(__file__).parent
    class Handler(BaseHTTPRequestHandler):
        def send(self, value, mime='application/json',code=200):
            raw=json.dumps(value).encode() if mime=='application/json' else value
            self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            try:
                url=urlparse(self.path);q=parse_qs(url.query);stem=q.get('stem',[''])[0]
                if url.path=='/api/index':return self.send(store.index())
                if url.path=='/api/state':return self.send(store.load(stem))
                if url.path in ('/api/image','/api/thumb'):
                    im=store.images[stem];path=store.root/im['file_name']
                    if url.path=='/api/image':return self.send(path.read_bytes(),'image/jpeg')
                    image=Image.open(path);image.thumbnail((96,96));b=io.BytesIO();image.save(b,format='JPEG');return self.send(b.getvalue(),'image/jpeg')
                if url.path=='/api/export':
                    data=store.export();self.send_response(200);self.send_header('Content-Type','application/zip');self.send_header('Content-Disposition',f'attachment; filename="Gripper_{store.tag}_reviewed.zip"');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
                if url.path in ('/','/app.js','/style.css'):
                    name={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}[url.path];mime={'index.html':'text/html; charset=utf-8','app.js':'text/javascript','style.css':'text/css'}[name]
                    return self.send((static/name).read_bytes(),mime)
                self.send({'error':'Not found'},code=404)
            except Exception as e:self.send({'error':str(e)},code=400)
        def do_POST(self):
            try:
                # No CORS. Custom header blocks cross-origin form submissions.
                if self.headers.get('X-Label-Editor')!='1':return self.send({'error':'Invalid request origin'},code=403)
                if self.headers.get('Origin') and self.headers['Origin'] != 'http://'+self.headers.get('Host',''):return self.send({'error':'Cross-origin writes are disabled'},code=403)
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<25_000_000:raise ValueError('Invalid request size')
                value=json.loads(self.rfile.read(length));url=urlparse(self.path);stem=parse_qs(url.query).get('stem',[''])[0]
                if url.path=='/api/save':return self.send(store.save(stem,value))
                self.send({'error':'Not found'},code=404)
            except RuntimeError as e:self.send({'error':str(e)},code=409)
            except Exception as e:self.send({'error':str(e)},code=400)
        def log_message(self,*args):pass
    return Handler


def dataset_tag(root):
    return root.name if root.name.startswith('real_v') and root.name[6:].isdigit() else 'real_v1'


def resolve_dataset(path):
    path=Path(path)
    if path.suffix.lower()=='.zip':
        destination=path.parent/(path.stem+'_editor_data')
        if not destination.exists():
            with zipfile.ZipFile(path) as z:
                for member in z.infolist():
                    target=(destination/member.filename).resolve()
                    if not target.is_relative_to(destination.resolve()):raise ValueError('Unsafe archive path')
                z.extractall(destination)
        path=destination
    if (path/'annotations_coco.json').exists():return path
    matches=list(path.glob('*/annotations_coco.json'))
    if len(matches)==1:return matches[0].parent
    raise ValueError('Choose the labelled dataset ZIP or the real_v1 folder containing annotations_coco.json')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',required=True,type=Path);p.add_argument('--edits',type=Path,default=None,help='Defaults to data/<dataset tag>_review_edits, e.g. data/real_v2_review_edits');p.add_argument('--port',type=int,default=8765);p.add_argument('--no-browser',action='store_true');p.add_argument('--host',default='127.0.0.1',choices=['127.0.0.1','0.0.0.0'],help='Use default local binding on your laptop; 0.0.0.0 is only for managed preview')
    p.add_argument('--tag',help='Name for the edits folder and export ZIP (default: real_vN from the folder name, else real_v1)')
    a=p.parse_args();root=resolve_dataset(a.dataset);tag=a.tag or dataset_tag(root)
    if not tag.replace('_','').replace('-','').isalnum():p.error('--tag may contain letters, digits, - and _ only')
    store=Store(root,a.edits or Path(f'data/{tag}_review_edits'),tag)
    server=ThreadingHTTPServer((a.host,a.port),make_handler(store));url=f'http://127.0.0.1:{a.port}'
    print(f'Label editor: {url}\nEdits: {store.edits}\nOriginal dataset preserved. Ctrl+C stops the server.',flush=True)
    if not a.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()


if __name__=='__main__':main()
