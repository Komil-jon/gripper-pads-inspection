"""Choose an operating confidence on validation images only, before test evaluation."""
from pathlib import Path
import argparse, collections, json, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from gripper_cv.metrics import box_iou


def matched_counts(predictions, truths, minimum_iou=.5):
    candidates=sorted(((box_iou(p['box'],box),i,j) for i,p in enumerate(predictions) for j,box in enumerate(truths)),reverse=True)
    used_p=set();used_g=set()
    for iou,i,j in candidates:
        if iou>=minimum_iou and i not in used_p and j not in used_g:used_p.add(i);used_g.add(j)
    return len(used_p),len(predictions)-len(used_p),len(truths)-len(used_g)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',type=Path,required=True);p.add_argument('--detector',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--device',default='0');p.add_argument('--split',default='val_real',choices=['val_real','val_synthetic']);p.add_argument('--beta',type=float,default=.5);a=p.parse_args()
    from ultralytics import YOLO
    from PIL import Image
    c=json.loads((a.dataset/'annotations_coco.json').read_text());images=[im for im in c['images'] if im['split']==a.split];anns=collections.defaultdict(list)
    for an in c['annotations']:
        if an['category_id']==1:
            x,y,w,h=an['bbox'];anns[an['image_id']].append([x,y,x+w,y+h])
    if not images or not sum(len(anns[im['id']]) for im in images):raise ValueError('Validation split needs target instances')
    thresholds=[.10,.15,.20,.25,.30,.35,.40,.45,.50,.55,.60,.65,.70,.75,.80,.85,.90]
    totals={t:[0,0,0] for t in thresholds};model=YOLO(str(a.detector))
    negatives=0
    for index,im in enumerate(images,1):
        with Image.open(a.dataset/im['file_name']) as image:
            result=model.predict(image.convert('RGB'),device=a.device,conf=min(thresholds),imgsz=768,max_det=20,verbose=False)[0]
        predictions=[{'box':box.tolist(),'score':float(score)} for box,score in zip(result.boxes.xyxy.cpu().numpy(),result.boxes.conf.cpu().numpy())]
        truth=anns[im['id']];negatives+=not truth
        for t in thresholds:
            counts=matched_counts([pr for pr in predictions if pr['score']>=t],truth)
            totals[t]=[old+new for old,new in zip(totals[t],counts)]
        print(f'Validation threshold sweep {index}/{len(images)}',flush=True)
    rows=[]
    for threshold,(tp,fp,fn) in totals.items():
        precision=tp/(tp+fp) if tp+fp else 0.;recall=tp/(tp+fn) if tp+fn else 0.;b2=a.beta*a.beta
        f=(1+b2)*precision*recall/(b2*precision+recall) if b2*precision+recall else 0.
        rows.append({'confidence':threshold,'tp':tp,'fp':fp,'fn':fn,'precision':precision,'recall':recall,'f_beta':f})
    chosen=max(rows,key=lambda row:(row['f_beta'],row['recall'],row['precision'],-row['confidence']))
    output={'split':a.split,'images':len(images),'negative_images':negatives,'beta':a.beta,'selection':'Maximum validation F-beta; beta<1 favours precision','selected_confidence':chosen['confidence'],'selected_validation_metrics':chosen,'candidates':rows,'limits':'Small same-session validation set. No empty-scene robustness guarantee; no test images used.'}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2))

if __name__=='__main__':main()
