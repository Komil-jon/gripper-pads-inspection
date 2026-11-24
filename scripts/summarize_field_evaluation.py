"""Validate a phone field-test ZIP and summarise genuine recorded trials.

Prints counts/manual visual ratings, never fabricated precision/recall or IoU.
Optional --output writes a JSON summary and a per-trial CSV next to it.
"""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import zipfile
from verify_capture_export import verify


def summarise(path):
    verified=verify(path);trials=[];specimens=set();reviews={k:Counter() for k in ['detection','segmentation','damage']}
    with zipfile.ZipFile(path) as z:
        manifest=csv.DictReader(io.StringIO(z.read('manifest.csv').decode()))
        for row in manifest:
            m=json.loads(z.read(row['metadata_path']))
            if m.get('collection_role')!='field_evaluation':continue
            included=m['inclusion']=='include';inspected=m['inspection_status']=='ok'
            ids=[i['specimen_id'] for i in m['actual_items']];specimens.update(ids)
            stages=m.get('stage_review',{});result=m.get('inspection_summary',{})
            for k in reviews:
                if included:reviews[k][stages.get(k,'not_reviewed')]+=1
            trials.append(dict(capture_id=m['capture_id'],session_id=m['evaluation_session_id'],trial_index=m['trial_index'],
                specimens=';'.join(ids),conditions=';'.join(i['condition'] for i in m['actual_items']),
                actual_pads=m['actual_target_count'],detected_pads=result.get('pads') if inspected else None,
                inspection_status=m['inspection_status'],inclusion=m['inclusion'],exclusion_reason=m.get('exclusion_reason',''),
                detection_review=stages.get('detection','not_reviewed'),segmentation_review=stages.get('segmentation','not_reviewed'),damage_review=stages.get('damage','not_reviewed')))
    summary={'export_verification':verified,'attempted_photo_trials':len(trials),'unique_physical_specimens':len(specimens),
        'included_trials':sum(t['inclusion']=='include' for t in trials),
        'excluded_but_preserved':sum(t['inclusion']=='exclude' for t in trials),
        'unscored_trials':sum(t['inspection_status']!='ok' for t in trials),
        'included_visual_ratings':{k:dict(v) for k,v in reviews.items()},
        'quantitative_detection_precision_recall':None,'quantitative_segmentation_IoU':None,
        'limitations':['Model overlays and subjective reviews are not independent ground-truth annotations.',
                      'Repeated photos of a physical specimen are correlated; report specimen count as well as image count.',
                      'Unknown conditions cannot establish damage-classification correctness; PatchCore scores unusual appearance.']}
    return summary,trials


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('zip',type=Path);p.add_argument('--output',type=Path);args=p.parse_args()
    summary,trials=summarise(args.zip)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(summary,indent=2)+'\n')
        if trials:
            with args.output.with_suffix('.csv').open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(trials[0]));writer.writeheader();writer.writerows(trials)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
