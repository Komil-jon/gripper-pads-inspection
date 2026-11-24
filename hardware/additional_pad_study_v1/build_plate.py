"""Reproduce the unscaled, rigidly positioned collection of sourced fingertips.

Requires numpy only. No contact geometry is edited or decimated.
"""
from pathlib import Path
import hashlib
import json
import struct
import numpy as np

ROOT = Path(__file__).resolve().parent
DT = np.dtype([('normal', '<f4', (3,)), ('vertices', '<f4', (3, 3)), ('attribute', '<u2')])
SOURCES = {
    'rough': ('62be692f72fbf63d290536c2d03479dadbbd0fcf', 'Emma L. D. Lieker', 'CC BY-NC-ND 4.0'),
    'pincher': ('188c08b5d4bd40ce83d322d2ab74ba12d166b5fd', 'Emma L. D. Lieker', 'CC BY-NC-ND 4.0'),
    'magpie': ('e86354217f99ef4cf1a37451095dafe4770bb000', 'Correll Robotics Lab', 'MIT'),
}

def write_stl(path, vertices):
    out = np.zeros(len(vertices), dtype=DT)
    out['vertices'] = vertices
    normals = np.cross(vertices[:,1]-vertices[:,0], vertices[:,2]-vertices[:,0])
    lengths = np.linalg.norm(normals, axis=1)
    np.divide(normals, lengths[:,None], out=normals, where=lengths[:,None] > 0)
    out['normal'] = normals
    with path.open('wb') as stream:
        stream.write(b'Unscaled gripper fingertip collection; see README for attribution'.ljust(80,b' '))
        stream.write(struct.pack('<I',len(out)))
        stream.write(out.tobytes())

def audit(v):
    points, faces = np.unique(v.reshape(-1,3), axis=0, return_inverse=True)
    faces = faces.reshape(-1,3)
    edges = np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1)
    _, counts = np.unique(edges,axis=0,return_counts=True)
    area2=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)
    return {'triangles':len(v), 'vertices':len(points), 'boundary_edges':int((counts==1).sum()),
            'nonmanifold_edges':int((counts>2).sum()),'zero_area_faces':int((area2==0).sum()),
            'signed_volume_mm3':float(np.einsum('ij,ij->i',v[:,0],np.cross(v[:,1],v[:,2])).sum()/6)}

def main():
    placed=[]; records=[]
    for name,(expected,author,license_name) in SOURCES.items():
        raw=(ROOT/'sources'/f'{name}.stl').read_bytes()
        blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert blob==expected, (name,blob)
        n=struct.unpack('<I',raw[80:84])[0]
        assert len(raw)==84+n*50
        v=np.frombuffer(raw,DT,offset=84,count=n)['vertices'].copy()
        if name!='magpie':
            # Source files contain an opposing pair, separated across X=0.
            left=(v[:,:,0]<0).all(axis=1); right=(v[:,:,0]>0).all(axis=1)
            assert (left|right).all()
            parts=[v[left],v[right]]
        else:
            # Lay the finger on its broad side; original thin Y dimension becomes Z.
            v=v[:,:,[0,2,1]]; v[:,:,1]*=-1
            parts=[v]
        for i,part in enumerate(parts):
            metrics=audit(part)
            print(name,i,metrics,flush=True)
            part-=part.min(axis=(0,1))
            if name=='rough': origin=np.array([i*55,0,0])
            elif name=='pincher': origin=np.array([i*55,40,0])
            else: origin=np.array([115,0,0])
            part+=origin
            lo=part.min(axis=(0,1));hi=part.max(axis=(0,1))
            records.append({'id':f'{name}_{i+1}','author':author,'license':license_name,
                'source_git_blob':blob,'source_sha256':hashlib.sha256(raw).hexdigest(),
                'bounds_mm':[lo.tolist(),hi.tolist()],'dimensions_mm':(hi-lo).tolist(),**metrics})
            placed.append(part)
    for i,a in enumerate(records):
        for b in records[i+1:]:
            alo,ahi=np.array(a['bounds_mm']);blo,bhi=np.array(b['bounds_mm'])
            assert not ((ahi[:2]>blo[:2])&(bhi[:2]>alo[:2])).all(),(a['id'],b['id'])
    allv=np.concatenate(placed)
    path=ROOT/'print'/'PRINT_5_ADDITIONAL_GRIPPER_FINGERTIPS.stl'
    write_stl(path,allv)
    summary={'units':'mm','scale':'100%; no scaling', 'parts':records,
             'envelope_mm':(allv.max((0,1))-allv.min((0,1))).tolist(),
             'output_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
             'limits':'Edge incidence checks do not establish absence of self-intersections. Slicer preview and physical inspection required.'}
    (ROOT/'mesh_audit.json').write_text(json.dumps(summary,indent=2))
    print('PLATE',summary['envelope_mm'],flush=True)

if __name__=='__main__': main()
