"""Audit immutable phone exports, with separately versioned reference annotations.

Predicted masks never become reference labels. Only explicitly reviewed reference
geometry contributes to quantitative metrics; all original attempts remain visible.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import csv
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import threading
import zipfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
MAX_ZIP = 256 * 1024 * 1024
MAX_EXPANDED = 768 * 1024 * 1024


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def atomic(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    temp.replace(path)


def iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0, x2-x1) * max(0, y2-y1)
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection
    return intersection / union if union > 0 else 0.


def match(predictions, references, minimum=.5):
    candidates = sorted(((iou(p['detection_bbox_xyxy_px'], g['bbox_xyxy']), i, j)
                         for i, p in enumerate(predictions) for j, g in enumerate(references)), reverse=True)
    used_p, used_g, pairs = set(), set(), []
    for overlap, i, j in candidates:
        if overlap >= minimum and i not in used_p and j not in used_g:
            used_p.add(i); used_g.add(j); pairs.append((i, j, overlap))
    return pairs, len(predictions)-len(used_p), len(references)-len(used_g)


def polygon_mask(polygons, size, holes=None):
    image = Image.new('1', tuple(size))
    draw = ImageDraw.Draw(image)
    for polygon in polygons:
        draw.polygon([tuple(point) for point in polygon], fill=1)
    for polygon in holes or []:
        draw.polygon([tuple(point) for point in polygon], fill=0)
    return np.asarray(image, dtype=bool)


def decode_mask(rle, size):
    counts = rle['counts']
    if rle['size'] != [size[1], size[0]] or rle.get('order') != 'F' or any(type(c) is not int or c < 0 for c in counts) or sum(counts) != size[0]*size[1]:
        raise ValueError('Invalid saved mask')
    return np.repeat(np.arange(len(counts)) % 2, counts).astype(bool).reshape((size[1], size[0]), order='F')


def fraction(n, d):
    return n/d if d else None


def metric_counts(tp, fp, fn):
    return {'tp': tp, 'fp': fp, 'fn': fn, 'precision': fraction(tp, tp+fp),
            'recall': fraction(tp, tp+fn), 'f1': fraction(2*tp, 2*tp+fp+fn)}


class FieldReview:
    def __init__(self, folder):
        self.root = Path(folder)
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()

    def folder(self, batch):
        if not re.fullmatch(r'field_[a-f0-9]{20}', batch):
            raise ValueError('Invalid field batch')
        folder = self.root / batch
        if not (folder/'index.json').is_file():
            raise ValueError('Unknown field batch')
        return folder

    def index(self, batch):
        return json.loads((self.folder(batch)/'index.json').read_text())

    def list(self):
        return [json.loads(p.read_text())['batch'] for p in sorted(self.root.glob('field_*/index.json'))]

    def import_zip(self, raw, filename='field-test.zip'):
        if not raw or len(raw) > MAX_ZIP:
            raise ValueError('Field ZIP must be at most 256 MB')
        digest = hashlib.sha256(raw).hexdigest()
        batch = 'field_' + digest[:20]
        with self.lock:
            if (self.root/batch/'index.json').is_file():
                if self.index(batch)['batch']['sha256'] != digest:
                    raise ValueError('Archive identifier collision')
                return self.summary(batch)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                names = z.namelist()
                if len(names) != len(set(names)) or len(names) > 10000 or sum(i.file_size for i in z.infolist()) > MAX_EXPANDED:
                    raise ValueError('Duplicate entries or expanded ZIP limit exceeded')
                for info in z.infolist():
                    path = PurePosixPath(info.filename)
                    if path.is_absolute() or '..' in path.parts or '\\' in info.filename or (info.external_attr >> 16) & 0o170000 == 0o120000:
                        raise ValueError('Unsafe ZIP member')
                    if info.flag_bits & 1:
                        raise ValueError('Encrypted ZIPs are unsupported')
                stage = Path(tempfile.mkdtemp(prefix='.field-import-', dir=self.root))
                try:
                    (stage/'original.zip').write_bytes(raw)
                    spec = importlib.util.spec_from_file_location('_field_export_verifier', ROOT/'scripts/verify_capture_export.py')
                    verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
                    verified = verifier.verify(stage/'original.zip')
                    manifest = list(csv.DictReader(io.StringIO(z.read('manifest.csv').decode('utf-8'))))
                    metadata = [json.loads(z.read(row['metadata_path'])) for row in manifest]
                    if {row['metadata_path'] for row in manifest} != {n for n in names if n.startswith('metadata/') and n.endswith('.json')}:
                        raise ValueError('Unindexed metadata in ZIP')
                    if not metadata or any(m.get('collection_role') != 'field_evaluation' for m in metadata):
                        raise ValueError('Import a field-test-only export')
                    metadata.sort(key=lambda m: (m['evaluation_session_id'], m['trial_index']))
                    sessions = json.loads(z.read('evaluation_sessions.json'))
                    if len(sessions)!=1 or {m['evaluation_session_id'] for m in metadata}!={sessions[0]['session_id']}:
                        raise ValueError('Import one session at a time using Export this test ZIP')
                    info = {'batch_id': batch, 'filename': Path(filename).name, 'sha256': digest,
                            'imported_at': timestamp(), 'trials': len(metadata), 'session_names': [s.get('name',s['session_id']) for s in sessions]}
                    atomic(stage/'index.json', {'batch': info, 'sessions': sessions, 'metadata': metadata, 'verification': verified})
                    atomic(stage/'review.json', {'source_sha256': digest, 'revision': 0, 'declaration': None, 'captures': {}})
                    (stage/'history').mkdir()
                    stage.rename(self.root/batch)
                except Exception:
                    shutil.rmtree(stage)
                    raise
            return self.summary(batch)

    def review(self, batch):
        return json.loads((self.folder(batch)/'review.json').read_text())

    def asset(self, batch, capture, kind):
        m = self.metadata(batch, capture)
        key = {'image': 'image_path', 'overlay': 'overlay_path', 'inspection': 'inspection_path'}.get(kind)
        if not key or key not in m:
            raise ValueError('Asset unavailable')
        with zipfile.ZipFile(self.folder(batch)/'original.zip') as z:
            return z.read(m[key])

    def metadata(self, batch, capture):
        for m in self.index(batch)['metadata']:
            if m['capture_id'] == capture:
                return m
        raise ValueError('Unknown capture')

    def capture(self, batch, capture):
        m = self.metadata(batch, capture)
        inspection = json.loads(self.asset(batch, capture, 'inspection')) if m.get('inspection_status') == 'ok' else None
        review = self.review(batch)
        return {'metadata': m, 'inspection': inspection, 'review': review['captures'].get(capture, {}),
                'revision': review['revision'], 'declaration': review['declaration']}

    def save(self, batch, payload):
        with self.lock:
            current = self.review(batch)
            if type(payload.get('expected_revision')) is not int or payload['expected_revision'] != current['revision']:
                raise ValueError('Review changed; reload before saving')
            if 'declaration' in payload:
                d = payload['declaration']
                if not isinstance(d, dict) or d.get('condition') not in ('intact', 'damaged', 'unknown') or not str(d.get('note', '')).strip():
                    raise ValueError('Declare a known condition with its source/note')
                current['declaration'] = {'condition': d['condition'], 'note': str(d['note'])[:2000], 'recorded_at': timestamp(), 'source': 'operator_declaration'}
            else:
                capture = payload['capture_id']; m = self.metadata(batch, capture)
                value = payload['review']; self.validate_review(value, m)
                current['captures'][capture] = {**value, 'saved_at': timestamp()}
            current['revision'] += 1
            atomic(self.folder(batch)/'history'/f"review_{current['revision']:06d}.json", current)
            atomic(self.folder(batch)/'review.json', current)
            return {'revision': current['revision'], 'saved': True}

    def import_reviews(self, batch, value, expected_revision):
        """Restore a portable sidecar only onto the exact original archive."""
        with self.lock:
            current = self.review(batch)
            if type(expected_revision) is not int or current['revision'] != expected_revision:
                raise ValueError('Review changed; reload before importing')
            if value.get('source_sha256') != self.index(batch)['batch']['sha256']:
                raise ValueError('These reference labels belong to another ZIP')
            captures=value.get('captures',{})
            if not isinstance(captures,dict): raise ValueError('Invalid reference review file')
            for capture, review in captures.items():self.validate_review(review,self.metadata(batch,capture))
            declaration=value.get('declaration')
            if declaration and (declaration.get('condition') not in ('intact','damaged','unknown') or not declaration.get('note')):
                raise ValueError('Invalid condition declaration')
            current['captures'].update(captures)
            if declaration: current['declaration']={**declaration,'imported_at':timestamp()}
            current['revision']+=1
            atomic(self.folder(batch)/'history'/f"review_{current['revision']:06d}.json",current)
            atomic(self.folder(batch)/'review.json',current)
            return {'saved':True,'revision':current['revision']}

    @staticmethod
    def validate_review(value, m):
        if not isinstance(value, dict) or value.get('condition', 'unknown') not in ('intact', 'damaged', 'unknown'):
            raise ValueError('Invalid review or condition')
        objects = value.get('objects', [])
        if not isinstance(objects, list) or len(objects) > 100:
            raise ValueError('Too many reference objects')
        w, h = m['width'], m['height']
        for o in objects:
            b = o.get('bbox_xyxy', [])
            if len(b) != 4 or any(type(n) not in (int, float) or not math.isfinite(n) for n in b) or not (0 <= b[0] < b[2] <= w and 0 <= b[1] < b[3] <= h):
                raise ValueError('Reference box outside the image')
            for kind in ('body', 'contact'):
                polygons = o.get(kind+'_polygons', [])
                holes = o.get(kind+'_holes', [])
                if not isinstance(polygons, list) or len(polygons) > 100:
                    raise ValueError('Invalid reference polygons')
                if not isinstance(holes, list) or len(holes)>100 or (holes and not polygons):
                    raise ValueError('A reference cutout requires its outer outline')
                for p in polygons+holes:
                    if not isinstance(p, list) or not 3 <= len(p) <= 2000 or any(len(xy) != 2 or any(type(n) not in (int, float) or not math.isfinite(n) for n in xy) or not (0 <= xy[0] < w and 0 <= xy[1] < h) for xy in p):
                        raise ValueError('Reference polygon outside the image')
                if type(o.get(kind+'_reviewed', False)) is not bool:
                    raise ValueError('Review flags must be boolean')
                if kind == 'body' and o.get('body_reviewed') and not polygons:
                    raise ValueError('A reviewed body needs a polygon')
            if o.get('contact_reviewed') and o.get('contact_polygons') and not o.get('body_polygons'):
                raise ValueError('Contact reference requires a body reference')
            if o.get('contact_reviewed') and o.get('body_reviewed'):
                body=polygon_mask(o.get('body_polygons',[]),[w,h],o.get('body_holes'));contact=polygon_mask(o.get('contact_polygons',[]),[w,h],o.get('contact_holes'))
                if (contact & ~body).any():raise ValueError('Contact reference must be inside the body reference')
        if type(value.get('boxes_reviewed', False)) is not bool:
            raise ValueError('Review flags must be boolean')

    def summary(self, batch):
        index, review = self.index(batch), self.review(batch)
        rows, groups, scores, seconds = [], defaultdict(list), [], []
        totals = Counter(); tp=fp=fn=reviewed=0; box_ious=[]; mask_values={'body': [], 'contact': []}
        with zipfile.ZipFile(self.folder(batch)/'original.zip') as z:
            for m in index['metadata']:
                r = json.loads(z.read(m['inspection_path'])) if m.get('inspection_status') == 'ok' else None
                objects = r['objects'] if r else []; v=review['captures'].get(m['capture_id'], {})
                condition = v.get('condition', 'unknown')
                if condition == 'unknown' and review['declaration']:
                    condition = review['declaration']['condition']
                if condition == 'unknown':
                    conditions={i.get('condition', 'unknown') for i in m['actual_items']}
                    condition=conditions.pop() if len(conditions)==1 else 'unknown'
                expected=m['actual_target_count']; n=len(objects)
                damages=[o.get('surface_damage', {}) for o in objects]
                # Existing checkpoint status is authoritative; field versions may use check_surface.
                scored=[d for d in damages if isinstance(d.get('score'),(float,int)) and math.isfinite(d['score']) and d.get('status') not in ('not_scored','unavailable')]
                flags=sum(d.get('status') in ('check','check_surface') for d in scored)
                if scored and not flags:
                    flags=sum(d['score']>r['model']['damage_threshold'] for d in scored)
                totals['analysed']+=r is not None;totals['detections']+=n;totals['expected_pads']+=expected
                totals['no_detection_trials']+=r is not None and n==0;totals['count_match_trials']+=r is not None and n==expected
                totals['unreviewed_count_shortfall']+=max(0,expected-n) if r else 0
                totals['scored_surfaces']+=len(scored);totals['flags']+=flags
                if condition=='intact':totals['intact_scored_surfaces']+=len(scored);totals['intact_false_alarms']+=flags
                if r: seconds.append(r.get('inference_seconds',0))
                scores.extend(d['score'] for d in scored)
                row={'trial':m['trial_index'],'capture_id':m['capture_id'],'specimen_ids':'; '.join(i['specimen_id'] for i in m['actual_items']),
                     'material':'; '.join(sorted({i['material'] for i in m['actual_items']})), 'expected':expected,'detected':n,
                     'inspection_status':m.get('inspection_status'),'inclusion':m.get('inclusion'), 'condition':condition,
                     'confidence':max((o['detection_score'] for o in objects),default=None),
                     'surface_score':max((d['score'] for d in scored),default=None),'surface_flag':bool(flags) if scored else None,
                     'body_area_px':sum(o['body']['area_px'] for o in objects),'contact_area_px':sum(o['contact_surface']['area_px'] for o in objects),
                     'boxes_reviewed':v.get('boxes_reviewed',False),'inference_seconds':r.get('inference_seconds') if r else None}
                rows.append(row);groups[row['material']].append(row)
                if v.get('boxes_reviewed') and r and m.get('inclusion')!='exclude':
                    reviewed+=1; pairs, extra, missed=match(objects,v.get('objects',[]));tp+=len(pairs);fp+=extra;fn+=missed
                    box_ious.extend(p[2] for p in pairs)
                    for kind,key in [('body','body'),('contact','contact_surface')]:
                        refs=v.get('objects',[])
                        # Full-image union IoU includes missed references and extra predictions.
                        if refs and all(o.get(kind+'_reviewed') for o in refs):
                            size=[m['width'],m['height']];truth=np.zeros((size[1],size[0]),bool);pred=truth.copy()
                            for o in refs:truth|=polygon_mask(o.get(kind+'_polygons',[]),size,o.get(kind+'_holes'))
                            for o in objects:pred|=decode_mask(o[key]['mask_rle'],size)
                            union=int((pred|truth).sum());mask_values[kind].append(float((pred&truth).sum())/union if union else 1.)
        by_material=[]
        for name, subset in groups.items():
            scored=[r for r in subset if r['surface_score'] is not None]
            by_material.append({'material':name,'trials':len(subset),'detected':sum(r['detected'] for r in subset),
                'no_detection':sum(r['detected']==0 and r['inspection_status']=='ok' for r in subset),
                'scored_surfaces':len(scored),'surface_flags':sum(r['surface_flag'] is True for r in subset),
                'image_detection_coverage':fraction(sum(r['detected']>0 for r in subset),len(subset))})
        numeric={'reviewed_images':reviewed,**metric_counts(tp,fp,fn),'box_iou_mean_matched':float(np.mean(box_ious)) if box_ious else None,
                 'body_iou_mean':float(np.mean(mask_values['body'])) if mask_values['body'] else None,
                 'contact_iou_mean':float(np.mean(mask_values['contact'])) if mask_values['contact'] else None,
                 'body_labelled_images':len(mask_values['body']),'contact_labelled_images':len(mask_values['contact'])}
        return {'batch':index['batch'],'sessions':index['sessions'],'revision':review['revision'],'declaration':review['declaration'],
                'totals':dict(totals),'by_material':by_material,'rows':rows,'reference_metrics':numeric,
                'inference_mean_s':float(np.mean(seconds)) if seconds else None,'inference_median_s':float(np.median(seconds)) if seconds else None,
                'score_range':[min(scores),max(scores)] if scores else None,
                'intact_false_alarm_rate':fraction(totals['intact_false_alarms'],totals['intact_scored_surfaces']),
                'limits':['Count coverage is not box-matched recall; confirmed reference boxes are needed.',
                          'IoU uses only explicitly reviewed independent polygons; predictions are not reference labels.',
                          'Missing detections are unassessed by PatchCore, not true negatives.',
                          'One-class intact data cannot estimate damage sensitivity, balanced accuracy or AUROC.',
                          'Threshold tuning makes this batch development/calibration data; evaluate on a fresh test batch.']}

    def sweep(self, batch, predictor, model_sha256, runtime=None):
        """Run stage 1 once at a low floor, then compare retained candidates.

        This is a separate detector experiment, never a retrospective change to
        the phone's frozen profile or to its stage-2/3 results.
        """
        index=self.index(batch);expected={s['inspection_profile']['detector_sha256'] for s in index['sessions'] if s.get('inspection_profile')}
        if expected!={model_sha256}:raise ValueError('Detector hash differs from the phone export')
        output={'source_sha256':index['batch']['sha256'],'detector_sha256':model_sha256,
                'created_at':timestamp(),'floor':.05,'runtime':runtime or {},'captures':{},
                'note':'Separate exploratory detector-only rerun. CPU/backend differences can affect scores. Lower thresholds cannot recover boxes from the old filtered export. Labels must be reviewed before accepting recall or IoU.'}
        with zipfile.ZipFile(self.folder(batch)/'original.zip') as z:
            for m in index['metadata']:
                with Image.open(io.BytesIO(z.read(m['image_path']))) as image:predictions=predictor(image.convert('RGB'),.05)
                for p in predictions:
                    self.validate_review({'objects':[{'bbox_xyxy':p['detection_bbox_xyxy_px']}],'condition':'unknown'},m)
                    if not math.isfinite(p['detection_score']) or not 0<=p['detection_score']<=1:raise ValueError('Invalid detector score')
                output['captures'][m['capture_id']]=predictions
        with self.lock:
            experiments=self.folder(batch)/'experiments';experiments.mkdir(exist_ok=True)
            output['experiment_id']=hashlib.sha256(json.dumps(output,sort_keys=True).encode()).hexdigest()[:20]
            atomic(experiments/('detector_'+output['experiment_id']+'.json'),output)
            atomic(self.folder(batch)/'detector_sweep.json',output)
        return self.sweep_summary(batch)

    def sweep_summary(self,batch):
        path=self.folder(batch)/'detector_sweep.json'
        if not path.is_file():return {'available':False}
        saved=json.loads(path.read_text());review=self.review(batch);metadata=self.index(batch)['metadata'];rows=[]
        for threshold in [.05,.10,.15,.20,.25,.30,.40,.50,.55,.60,.65,.70,.75,.80,.90]:
            totals=Counter();draft=Counter();reviewed=0;draft_images=0
            for m in metadata:
                predictions=[p for p in saved['captures'][m['capture_id']] if p['detection_score']>=threshold]
                totals['detections']+=len(predictions);totals['images_with_detections']+=bool(predictions)
                ref=review['captures'].get(m['capture_id'],{})
                if ref.get('objects'):
                    pairs,fp,fn=match(predictions,ref['objects']);draft.update(tp=len(pairs),fp=fp,fn=fn);draft_images+=1
                if ref.get('boxes_reviewed') and m.get('inclusion')!='exclude':
                    pairs,fp,fn=match(predictions,ref.get('objects',[]));totals.update(tp=len(pairs),fp=fp,fn=fn);reviewed+=1
            row={'confidence':threshold,**dict(totals),'reviewed_images':reviewed,'draft_label_images':draft_images,
                 'draft_reference_metrics':metric_counts(draft['tp'],draft['fp'],draft['fn'])}
            if not reviewed:row.update(tp=None,fp=None,fn=None)
            rows.append(row)
        return {k:v for k,v in saved.items() if k!='captures'}|{'available':True,'rows':rows}

    def export(self, batch):
        out=io.BytesIO();summary=self.summary(batch)
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('field_summary.json',json.dumps(summary,indent=2,allow_nan=False))
            z.writestr('reference_reviews.json',(self.folder(batch)/'review.json').read_bytes())
            if (self.folder(batch)/'detector_sweep.json').exists():
                z.writestr('detector_sweep.json',(self.folder(batch)/'detector_sweep.json').read_bytes())
                z.writestr('detector_sweep_summary.json',json.dumps(self.sweep_summary(batch),indent=2))
            for experiment in sorted((self.folder(batch)/'experiments').glob('*.json')):
                z.writestr('experiments/'+experiment.name,experiment.read_bytes())
            table=io.StringIO();writer=csv.DictWriter(table,fieldnames=list(summary['rows'][0]));writer.writeheader();writer.writerows(summary['rows'])
            z.writestr('field_trials.csv',table.getvalue())
            z.writestr('README.txt','Original phone ZIP remains immutable. Reviews/declarations are separate. Predictions are not reference labels. Only checked independent boxes/polygons contribute to reference metrics.\n')
        return out.getvalue()
