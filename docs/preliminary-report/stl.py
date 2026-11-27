import numpy as np, struct
def load(path):
    b=open(path,'rb').read()
    n=struct.unpack_from('<I',b,80)[0] if len(b)>84 else 0
    if len(b)==84+50*n:
        dt=np.dtype([('n','<f4',(3,)),('v','<f4',(3,3)),('a','<u2')])
        return np.frombuffer(b,dt,count=n,offset=84)['v'].astype(float)
    v=[list(map(float,l.split()[1:4])) for l in b.decode(errors='ignore').splitlines() if l.strip().startswith('vertex')]
    return np.array(v).reshape(-1,3,3)
