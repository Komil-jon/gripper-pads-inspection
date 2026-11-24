"""Validate an Android capture ZIP without extracting or creating labels."""
import argparse, csv, hashlib, io, json, zipfile
from collections import Counter
from pathlib import Path
from PIL import Image


def profile_digest(profile):
    def normalise(value):
        if isinstance(value,dict): return {k:normalise(v) for k,v in value.items()}
        if isinstance(value,list): return [normalise(v) for v in value]
        if isinstance(value,float) and value.is_integer(): return int(value)
        return value
    return hashlib.sha256(json.dumps(normalise(profile),sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def verify_field(z, m, image_hash, session):
    if not m.get('actual_items_confirmed'): raise ValueError('Field actual items were not confirmed')
    if not isinstance(m.get('trial_index'), int) or not 1 <= m['trial_index'] <= session['target_trials']:
        raise ValueError('Field trial index outside session target')
    if m.get('evaluation_session', {}).get('setup_notes') != session['setup_notes']:
        raise ValueError('Field setup changed within a session')
    items=m['actual_items']
    if len({i['specimen_id'] for i in items}) != len(items): raise ValueError('Duplicate physical specimen in trial')
    if any(i.get('condition') not in ('intact','damaged','unknown') for i in items): raise ValueError('Missing pre-analysis condition')
    if m.get('inclusion') not in ('include','exclude'): raise ValueError('Missing trial inclusion')
    if m['inclusion']=='exclude' and not m.get('exclusion_reason','').strip(): raise ValueError('Excluded trial has no reason')
    if m.get('inspection_status')!='ok':
        if m.get('inspection_status') not in ('pending','unavailable'): raise ValueError('Invalid inspection status')
        return
    raw=z.read(m['inspection_path']); overlay=z.read(m['overlay_path'])
    if hashlib.sha256(raw).hexdigest()!=m['inspection_sha256']: raise ValueError('Inspection sidecar hash mismatch')
    if hashlib.sha256(overlay).hexdigest()!=m['overlay_sha256']: raise ValueError('Overlay hash mismatch')
    r=json.loads(raw); profile=r['inspection_profile']; pid=profile_digest(profile)
    if pid!=r['inspection_profile_id'] or pid!=session['inspection_profile_id'] or pid!=m['inspection_profile_id']:
        raise ValueError('Field model/threshold profile mismatch')
    if r['image_sha256']!=image_hash or r['request_id']!=m['capture_id'] or r['image']['sha256']!=image_hash:
        raise ValueError('Inspection belongs to a different photo')
    if (r['width'],r['height'])!=(m['width'],m['height']): raise ValueError('Inspection dimensions mismatch')
    if r['summary']['stages']!=['detection','contact_segmentation','surface_damage']:
        raise ValueError('Missing inspection stage')
    for key in ['detector_sha256','segmenter_sha256','damage_model_sha256']:
        if r['model'][key]!=profile[key] or len(profile[key])!=64: raise ValueError('Inspection model identity mismatch')
    for key in ['detector_confidence','segmentation_threshold']:
        if r['settings'][key]!=profile[key]: raise ValueError('Inspection threshold differs from frozen profile')
    if 'detector_image_size' in profile and r['settings'].get('detector_image_size')!=profile['detector_image_size']:
        raise ValueError('Detector input size differs from frozen profile')
    if r['model'].get('damage_threshold')!=profile['damage_threshold']: raise ValueError('Damage threshold differs from frozen profile')
    if r['summary']['pads']!=len(r['objects']): raise ValueError('Inspection object count mismatch')
    if r.get('overlay_sha256')!=m['overlay_sha256']: raise ValueError('Overlay provenance mismatch')
    for obj in r['objects']:
        x1,y1,x2,y2=obj['detection_bbox_xyxy_px']
        if not 0<=x1<=x2<=m['width'] or not 0<=y1<=y2<=m['height'] or not 0<=obj['detection_score']<=1:
            raise ValueError('Invalid field detection box')
        for name in ['body','contact_surface']:
            geometry=obj[name];mask=geometry['mask_rle'];counts=mask['counts']
            if mask['size']!=[m['height'],m['width']] or mask['order']!='F' or any(not isinstance(x,int) or x<0 for x in counts) or sum(counts)!=m['width']*m['height'] or sum(counts[1::2])!=geometry['area_px']:
                raise ValueError('Invalid inspection mask RLE')
        if 'status' not in obj.get('surface_damage',{}): raise ValueError('Missing surface score status')
    with Image.open(io.BytesIO(overlay)) as shown:
        if shown.format!='JPEG': raise ValueError('Invalid overlay format')
        shown.verify()


def verify(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)): raise ValueError('Duplicate ZIP entry')
        bad=z.testzip()
        if bad: raise ValueError('Corrupt ZIP entry: '+bad)
        rows=list(csv.DictReader(io.StringIO(z.read('manifest.csv').decode('utf-8'))))
        sessions={};field_indices={}
        if 'evaluation_sessions.json' in names:
            for s in json.loads(z.read('evaluation_sessions.json')):
                if s['session_id'] in sessions: raise ValueError('Duplicate evaluation session')
                sessions[s['session_id']]=s
        ids=set(); outcomes=Counter(); materials=Counter();field_count=0;inspected=0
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
            if m.get('collection_role')=='field_evaluation':
                sid=m.get('evaluation_session_id')
                if sid not in sessions: raise ValueError('Field session missing from export')
                verify_field(z,m,actual,sessions[sid]);field_count+=1
                inspected+=m.get('inspection_status')=='ok'
                indices=field_indices.setdefault(sid,set())
                if m['trial_index'] in indices: raise ValueError('Duplicate field trial index')
                indices.add(m['trial_index'])
            elif m.get('prediction_status')=='ok':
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
        for indices in field_indices.values():
            if indices!=set(range(1,len(indices)+1)): raise ValueError('Missing field trial(s); export must preserve all attempts')
        return {'verified_captures':len(rows),'field_test_captures':field_count,'field_test_inspected':inspected,'outcomes':dict(outcomes),'material_scene_counts':dict(materials),'labels_created':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('zip',type=Path);a=p.parse_args()
    print(json.dumps(verify(a.zip),indent=2))
