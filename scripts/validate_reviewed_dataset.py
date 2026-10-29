"""Validate human-reviewed COCO/ID masks without changing any labels."""
from pathlib import Path
import argparse, collections, hashlib, json
import numpy as np
from PIL import Image

EXPECTED_SPLITS={'train_real':56,'val_real':14,'test_real':17,'review_only':13}


def decode_rle(rle):
    counts=rle['counts'];shape=rle['size']
    if not isinstance(counts,list) or any(type(n)!=int or n<0 for n in counts):raise ValueError('Expected nonnegative uncompressed RLE counts')
    if sum(counts)!=shape[0]*shape[1]:raise ValueError('Invalid RLE length')
    return np.repeat(np.arange(len(counts),dtype=np.uint8)%2,counts).reshape(shape,order='F').astype(bool)


def validate(root, output=None, require_approved=True):
    root=Path(root);c=json.loads((root/'annotations_coco.json').read_text());images={i['id']:i for i in c['images']}
    if len(images)!=len(c['images']):raise ValueError('Duplicate image IDs')
    splits=collections.Counter(i['split'] for i in images.values())
    if dict(splits)!=EXPECTED_SPLITS:raise ValueError(f'Frozen split changed: {dict(splits)}')
    groups=collections.defaultdict(set);anns=collections.defaultdict(list);counts=collections.Counter();hashes=set();annotation_ids=set()
    for an in c['annotations']:
        if an['id'] in annotation_ids:raise ValueError('Duplicate annotation IDs')
        annotation_ids.add(an['id']);anns[an['image_id']].append(an)
        if an['image_id'] not in images or an['category_id'] not in (1,2):raise ValueError('Unknown image/category')
    manifest=json.loads((root/'source_manifest.json').read_text());original={Path(i['file_name']).stem:i for i in manifest['images']}
    for iid,im in images.items():
        stem=Path(im['file_name']).stem
        if not (root/im['file_name']).resolve().is_relative_to(root.resolve()):raise ValueError('Unsafe image path')
        if require_approved and (im.get('annotation_status')!='approved' or not im.get('human_reviewed')):raise ValueError(f'{stem} not approved')
        groups[im['layout_group']].add(im['split'])
        sha=hashlib.sha256((root/im['file_name']).read_bytes()).hexdigest()
        if sha!=original[stem]['prepared_sha256'] or sha in hashes:raise ValueError('Original-image hash mismatch or duplicate')
        hashes.add(sha)
        with Image.open(root/im['file_name']) as photo:
            if photo.size!=(im['width'],im['height']):raise ValueError('Image size mismatch')
        maps={k:np.asarray(Image.open(root/k/(stem+'.png'))) for k in ['all_components','target_instances','contact_instances']}
        if any(a.shape!=(im['height'],im['width']) for a in maps.values()):raise ValueError('Mask shape mismatch')
        body,contact,allmap=maps['target_instances'],maps['contact_instances'],maps['all_components']
        if np.any((body>0)&(body!=allmap)) or np.any((contact>0)&(contact!=body)):raise ValueError('Mask nesting or instance identity mismatch')
        meta=json.loads((root/'metadata'/(stem+'.json')).read_text());ids=[o['instance_id'] for o in meta['objects']]
        if len(ids)!=len(set(ids)) or not set(np.unique(allmap)).issubset({0,*ids}):raise ValueError('Metadata instance IDs inconsistent')
        targets={o['instance_id'] for o in meta['objects'] if o['kind']=='target_fingertip'}
        if not np.array_equal(body,np.where(np.isin(allmap,list(targets)),allmap,0)):raise ValueError('Target/hardware mask mismatch')
        for o in meta['objects']:
            if require_approved and not o['reviewed']:raise ValueError('Unchecked object')
            counts[o['kind']]+=1
        seen=set()
        for an in anns[iid]:
            key=(an['category_id'],an['instance_id'])
            if key in seen:raise ValueError('Repeated per-instance annotation')
            seen.add(key);expected=(body if an['category_id']==1 else contact)==an['instance_id'];mask=decode_rle(an['segmentation'])
            if not np.array_equal(mask,expected):raise ValueError(f'{stem}: COCO and PNG differ')
            y,x=np.where(expected)
            if not x.size:raise ValueError('Empty annotation')
            box=[int(x.min()),int(y.min()),int(x.max()-x.min()+1),int(y.max()-y.min()+1)]
            if an['area']!=int(expected.sum()) or an['bbox']!=box:raise ValueError('Area/bbox mismatch')
            if require_approved and not an.get('independently_human_verified'):raise ValueError('Unverified annotation')
        for cat,array in [(1,body),(2,contact)]:
            for instance in np.unique(array):
                if instance and (cat,int(instance)) not in seen:raise ValueError('Mask missing a COCO annotation')
        counts['visible_contact_instances']+=len(np.unique(contact))-(0 in np.unique(contact))
    # Review-only images may share a family with a training image, but never enter learning/scoring.
    if any(len(v-{'review_only'})>1 for v in groups.values()):raise ValueError('Layout-family leakage across eligible splits')
    report={'images':len(images),'annotations':len(c['annotations']),'splits':dict(splits),'instances':dict(counts),
            'all_images_approved':all(im.get('annotation_status')=='approved' for im in images.values()),
            'checks':['source image hashes','exact COCO/PNG RLE equality','areas and boxes','instance nesting','review flags','frozen group-aware splits'],
            'annotation_status':'Owner manually reviewed/corrected; not independently metrologically verified',
            'coco_sha256':hashlib.sha256((root/'annotations_coco.json').read_bytes()).hexdigest()}
    if output:Path(output).write_text(json.dumps(report,indent=2))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',type=Path,required=True);p.add_argument('--output',type=Path);a=p.parse_args();print(json.dumps(validate(a.dataset,a.output),indent=2))
