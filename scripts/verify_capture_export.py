"""Validate an Android capture ZIP without extracting or creating labels."""
import argparse, csv, hashlib, io, json, zipfile
from collections import Counter
from pathlib import Path
from PIL import Image


def verify(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)): raise ValueError('Duplicate ZIP entry')
        bad=z.testzip()
        if bad: raise ValueError('Corrupt ZIP entry: '+bad)
        rows=list(csv.DictReader(io.StringIO(z.read('manifest.csv').decode('utf-8'))))
        ids=set(); outcomes=Counter(); materials=Counter()
        for row in rows:
            capture=row['capture_id']
            if capture in ids: raise ValueError('Duplicate capture ID')
            ids.add(capture)
            m=json.loads(z.read(row['metadata_path']))
            raw=z.read(row['image_path']); actual=hashlib.sha256(raw).hexdigest()
            if actual!=row['image_sha256'] or actual!=m['image_sha256']: raise ValueError('Photo hash mismatch: '+capture)
            if m['capture_id']!=capture or m['image_path']!=row['image_path']: raise ValueError('Manifest mismatch: '+capture)
            with Image.open(io.BytesIO(raw)) as image:
                if image.format!='JPEG' or image.size!=(m['width'],m['height']): raise ValueError('Image dimensions/format mismatch: '+capture)
                image.verify()
            if m['annotation_status']!='unlabelled': raise ValueError('Unexpected annotation status')
            prediction=m.get('prediction',{})
            if m.get('prediction_status')=='ok':
                if prediction.get('image_sha256')!=actual: raise ValueError('Wrong prediction frame: '+capture)
                if (prediction.get('width'),prediction.get('height'))!=(m['width'],m['height']): raise ValueError('Prediction dimensions mismatch')
                if not prediction.get('model',{}).get('sha256'): raise ValueError('Missing model identity')
                for p in prediction.get('predictions',[]):
                    x1,y1,x2,y2=p['bbox_xyxy']
                    if not (0<=x1<=x2<=m['width'] and 0<=y1<=y2<=m['height'] and 0<=p['confidence']<=1): raise ValueError('Invalid prediction box')
            elif m['outcome']!='not_evaluated': raise ValueError('Outcome assigned without predictions')
            if len(m['actual_items'])!=m['actual_target_count']: raise ValueError('Actual count mismatch')
            outcomes[m['outcome']]+=1
            materials.update(set(i['material'] for i in m['actual_items']))
        image_names={n for n in names if n.startswith('images/') and n.endswith('.jpg')}
        if image_names!={r['image_path'] for r in rows}: raise ValueError('Unindexed/missing image')
        return {'verified_captures':len(rows),'outcomes':dict(outcomes),'material_scene_counts':dict(materials),'labels_created':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('zip',type=Path);a=p.parse_args()
    print(json.dumps(verify(a.zip),indent=2))
