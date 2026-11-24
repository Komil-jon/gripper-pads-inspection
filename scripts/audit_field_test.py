"""Audit a phone field ZIP and make a portable results report, without changing it."""
import argparse
import base64
import csv
import hashlib
import html
import io
import json
from pathlib import Path
import sys
import zipfile

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from gripper_station.field_review import FieldReview


def report(store,batch,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    summary=store.summary(batch);reviews=store.review(batch);sweep=store.sweep_summary(batch)
    specific=summary['batch']['sha256']=='c2ef1d01af94761f05b55a1ffc9da44b5293e81a884ea6c903fb5940a4aa6c09'
    intact=reviews.get('declaration',{}).get('condition')=='intact' if reviews.get('declaration') else False
    declaration_notice=('All specimens are undamaged, confirmed by the operator after capture.' if intact else 'No whole-batch undamaged declaration is recorded; use the per-trial known conditions.')
    (output/'summary.json').write_text(json.dumps(summary,indent=2))
    (output/'reference_reviews.json').write_text(json.dumps(reviews,indent=2))
    (output/'detector_sweep_summary.json').write_text(json.dumps(sweep,indent=2))
    with (output/'trials.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary['rows'][0]));writer.writeheader();writer.writerows(summary['rows'])
    if sweep.get('rows'):
        rows=[{'confidence':r['confidence'],'images_with_any_box':r['images_with_detections'],'retained_boxes':r['detections'],
               **{'draft_'+k:v for k,v in r['draft_reference_metrics'].items()},'reviewed_reference_images':r['reviewed_images']} for r in sweep['rows']]
        with (output/'thresholds.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    def pct(v):return 'Pending' if v is None else f'{v*100:.1f}%'
    def table(headers,rows):return '<table><tr>'+''.join('<th>'+html.escape(str(h))+'</th>' for h in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)+'</table>'
    t=summary['totals'];profile=summary['sessions'][0]['inspection_profile']
    blocks=['<!doctype html><html><head><meta charset="utf-8"><title>Conveyor field-test results</title><style>body{font:16px/1.55 system-ui;color:#172c32;max-width:1100px;margin:auto;padding:40px;background:#f7f8f7}h1,h2{line-height:1.2}table{border-collapse:collapse;width:100%;background:white;margin:20px 0}td,th{padding:10px;border-bottom:1px solid #d8dfdf;text-align:left}.notice{padding:18px;background:#fff2d4;border-radius:12px}.photos{display:flex;gap:15px;flex-wrap:wrap}.photos img{max-height:390px;max-width:45%;object-fit:contain}details{background:white;margin:15px 0;padding:15px;border-radius:12px}small{color:#53646b}code{word-break:break-all}</style></head><body>',
      '<h1>Conveyor field-test results</h1><p>Original session: '+html.escape(summary['sessions'][0]['name'])+'</p>',
      '<p class="notice"><b>'+declaration_notice+'</b> Original app conditions remain unchanged; separate declarations record corrections. Predicted masks are not reference labels. Any supplied unchecked outlines/boxes remain drafts, with their source recorded in the review sidecar. Only checked independent labels contribute to the final reference metrics.</p>',
      table(['Saved baseline metric','Result'],[
        ['Photos / registered specimen IDs',f"{summary['batch']['trials']} / {len({i['specimen_id'] for m in store.index(batch)['metadata'] for i in m['actual_items']})}"],
        ['Saved detector confidence threshold',profile['detector_confidence']],['Segmentation threshold',profile['segmentation_threshold']],
        ['Images with one retained detection',f"{t['count_match_trials']}/{summary['batch']['trials']} ({pct(t['count_match_trials']/summary['batch']['trials'])})"],
        ['No detection; later stages unassessed',t['no_detection_trials']],['PatchCore scored surfaces',t['scored_surfaces']],
        ['Undamaged surfaces flagged',f"{t['intact_false_alarms']}/{t['intact_scored_surfaces']} ({pct(summary['intact_false_alarm_rate'])})"],
        ['Normal surface verdicts across all trials',f"{t['scored_surfaces']-t['flags']}/{summary['batch']['trials']}"],
        ['Saved PatchCore threshold (provisional)',profile['damage_threshold']],['Observed intact score range',summary['score_range']],
        ['Mean / median recorded inference',f"{summary['inference_mean_s']*1000:.1f} / {summary['inference_median_s']*1000:.1f} ms"],
        ['Checked box precision / recall',pct(summary['reference_metrics']['precision'])+' / '+pct(summary['reference_metrics']['recall'])],['Checked body / contact IoU',pct(summary['reference_metrics']['body_iou_mean'])+' / '+pct(summary['reference_metrics']['contact_iou_mean'])],['Damage sensitivity, balanced accuracy, AUROC','Unavailable: no damaged examples' if specific else 'Not computed; requires matched damaged/intact reference examples']]),
      '<h2>Recorded material groups</h2>'+table(['Material','Photos','Detected','No detection','Scored surfaces','False alarms'],[[g[k] for k in ['material','trials','detected','no_detection','scored_surfaces','surface_flags']] for g in summary['by_material']]),
      '<h2>Detector threshold experiment</h2><p>The exact detector checkpoint hash matches the original export. A separate CPU detector-only run generated candidates at confidence 0.05; the phone baseline and all saved masks/PatchCore outputs remain unchanged. These exploratory counts use <b>draft</b> independent boxes at IoU ≥0.5 and are awaiting review. “Any box” includes hardware false positives. No production threshold was silently changed.</p>']
    if sweep.get('rows'):
        blocks.append(table(['Threshold','Frames with any box','Boxes','Draft TP','Draft FP','Draft missed','Draft precision','Draft recall'],[[r['confidence'],r['images_with_detections'],r['detections'],r['draft_reference_metrics']['tp'],r['draft_reference_metrics']['fp'],r['draft_reference_metrics']['fn'],pct(r['draft_reference_metrics']['precision']),pct(r['draft_reference_metrics']['recall'])] for r in sweep['rows']]))
    resolution=output/'resolution_diagnostic_1280.json'
    if resolution.is_file():
        diagnostic=json.loads(resolution.read_text())
        blocks.append('<h2>Separate larger-input diagnostic</h2><p>Detector only, input 1280 pixels, same checkpoint. These comparisons use draft boxes and have not rerun segmentation or PatchCore for the additional detections. The saved baseline remains unchanged.</p>'+table(['Input size','Confidence','Draft matches','Draft extras','Draft misses'],[[r['imgsz'],r['confidence'],r['tp'],r['fp'],r['fn']] for r in diagnostic['rows']]))
    blocks += ['<p>A lower threshold is not enough to guarantee detection of every pad. Many added boxes cover mounting/edge hardware. Review the draft boxes first, define the fixed belt region if needed, and validate the selected threshold on new photos including empty-belt/clutter scenes. Once this batch informs threshold selection it is calibration/development data, not an untouched final test.</p>',
      ('<h2>Segmentation and PatchCore checks</h2><p>Trial 24 has a small predicted body/contact region (4,862 / 452 pixels) despite a visibly larger pad. Its score (3.32584) is above the provisional threshold. This is a raw end-to-end false alarm, but the contact extraction must be checked before treating the score as an example of a correctly isolated normal surface. Trial 36 is the other false alarm (2.95518). Do not simply raise the damage threshold until these disappear: there are no damaged examples here to measure the resulting missed-damage rate.</p>' if specific else '<h2>Segmentation and PatchCore checks</h2><p>Inspect localisation and contact masks before using anomaly scores for calibration. Keep failed detections distinct from normal surface verdicts. Damage sensitivity requires known damaged examples.</p>'),
      '<h2>Review in Inspection control</h2><ol><li>Update the GitHub project and run Start_studio.command.</li><li>Open <b>Field tests</b>, import the original phone ZIP, then use <b>Import reference reviews</b> with reference_reviews.json from this pack.</li><li>Check/correct boxes and body outlines; draw the visible contact face independently. Only explicitly checked references contribute to precision/recall and IoU. Use holes/cutouts to exclude mounting holes.</li><li>Use <b>Export results &amp; labels</b> to save updated metrics and sidecars. The original ZIP stays unchanged.</li></ol>',
      '<h2>Next scratch experiment</h2><p>Keep the same physical specimen IDs, camera position, lighting and views. Photograph an intact paired baseline, apply a recorded scratch, and photograph the damaged state. Check localisation/contact masks before using the score for calibration. Keep calibration specimens separate from a final held-out damaged/intact set. PatchCore measures unusual appearance; its score is not a calibrated probability, scratch depth or mechanical severity.</p>',
      '<h2>All '+str(summary['batch']['trials'])+' trials</h2><p>Recorded material/design names are retained and have not been independently confirmed from shape or colour. Actual counts come from operator metadata; independent reference checks are recorded separately. No failed trial has been removed.</p>',
      table(['Trial','Registered ID','Detected','Confidence','PatchCore score','Surface verdict'],[[r['trial'],r['specimen_ids'],r['detected'],'—' if r['confidence'] is None else f"{r['confidence']:.4f}",'Unassessed' if r['surface_score'] is None else f"{r['surface_score']:.5f}",'Unassessed' if r['surface_flag'] is None else ('False alarm (undamaged)' if r['condition']=='intact' else 'Flagged') if r['surface_flag'] else 'Within normal'] for r in summary['rows']])]
    for row in summary['rows']:
        m=store.metadata(batch,row['capture_id']);v=reviews['captures'].get(row['capture_id'],{});box=(v.get('objects') or [{}])[0].get('bbox_xyxy',[0,0,m['width'],m['height']]);margin=120
        crop=[max(0,box[0]-margin),max(0,box[1]-margin),min(m['width'],box[2]+margin),min(m['height'],box[3]+margin)]
        def thumbnail(kind):
            with Image.open(io.BytesIO(store.asset(batch,m['capture_id'],kind))) as im:
                scale=im.width/m['width'];region=im.crop(tuple(round(p*scale) for p in crop));region.thumbnail((500,430));buf=io.BytesIO();region.convert('RGB').save(buf,format='JPEG',quality=85)
            return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
        blocks.append('<details><summary>Trial '+str(row['trial'])+' · '+html.escape(row['specimen_ids'])+' · '+('No detection' if not row['detected'] else 'Surface flagged' if row['surface_flag'] else 'Detected')+'</summary><div class="photos"><img alt="Original pad crop" src="'+thumbnail('image')+'">'+('<img alt="Saved model overlay crop" src="'+thumbnail('overlay')+'">' if m.get('overlay_path') else '')+'</div></details>')
    blocks += ['<h2>Provenance and limits</h2><p>Original ZIP SHA-256: <code>'+summary['batch']['sha256']+'</code></p><p>Detector SHA-256: <code>'+profile['detector_sha256']+'</code></p><ul>'+''.join('<li>'+html.escape(s)+'</li>' for s in summary['limits'])+'</ul><p>Earlier preliminary-report/test-set metrics describe different images and are not interchangeable with this conveyor batch.</p></body></html>']
    (output/'Field_Test_Results.html').write_text('\n'.join(blocks))
    (output/'review_export.zip').write_bytes(store.export(batch))
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('zip',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--all-undamaged-note',help='Separate owner/operator confirmation, not a change to original metadata')
    p.add_argument('--references',type=Path);p.add_argument('--detector',type=Path,help='Optional exact-checkpoint exploratory detector sweep');p.add_argument('--detector-size',type=int,choices=[768,1024,1280],default=768)
    a=p.parse_args();store=FieldReview(a.output/'review_store');s=store.import_zip(a.zip.read_bytes(),a.zip.name);batch=s['batch']['batch_id']
    if a.all_undamaged_note:store.save(batch,{'expected_revision':store.review(batch)['revision'],'declaration':{'condition':'intact','note':a.all_undamaged_note}})
    if a.references:store.import_reviews(batch,json.loads(a.references.read_text()),store.review(batch)['revision'])
    if a.detector:
        import torch,ultralytics
        from ultralytics import YOLO
        torch.set_num_threads(2);model=YOLO(str(a.detector))
        def predict(image,floor):
            r=model.predict(image,conf=floor,imgsz=a.detector_size,max_det=20,device='cpu',verbose=False)[0]
            return [{'detection_bbox_xyxy_px':b.tolist(),'detection_score':float(s)} for b,s in zip(r.boxes.xyxy.cpu().numpy(),r.boxes.conf.cpu().numpy())]
        store.sweep(batch,predict,hashlib.sha256(a.detector.read_bytes()).hexdigest(),{'device':'cpu','torch':torch.__version__,'ultralytics':ultralytics.__version__,'imgsz':a.detector_size,'max_det':20})
    summary=report(store,batch,a.output);print(json.dumps(summary['totals'],indent=2))


if __name__=='__main__':main()
