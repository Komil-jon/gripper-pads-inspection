"""Fetch the unmodified, attributed community C920 model; verify Git blob IDs."""
from pathlib import Path
import hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'05_CAMERA_REFERENCE'
FILES={
 'logitech-c920.step':'3eb2473e462c5c5ce86dabc524955b702220ff8d',
 'logitech-c920.FCStd':'6f555a353ed70751712ecfaf6799be4ca4d5fcdb',
 'LICENSE':'0ddca8a726b00f13e68945f719a29cde215b4435',
 'README.markdown':'71a0a9f3b5c5eb43eb9ce8c35ebcd0b5b082f2e6',
}
records=[]
for name,expected in FILES.items():
 url='https://raw.githubusercontent.com/sci-bots/logitech-c920/master/'+name
 with urllib.request.urlopen(url,timeout=60) as r: data=r.read()
 git=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
 assert git==expected,(name,git,expected)
 (DEST/name).write_bytes(data)
 records.append(dict(file=name,url=url,git_blob=git,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data)))
(DEST/'PROVENANCE.json').write_text(json.dumps({'retrieved':'2026-11-30','source':'https://github.com/sci-bots/logitech-c920','original_model_credit':'Ahmet Taskiran on GrabCAD, as credited by sci-bots','licence_as_published':'MIT, sci-bots 2017','oem_model':False,'files':records},indent=2)+'\n')
print(json.dumps([{'file':r['file'],'bytes':r['bytes'],'sha256':r['sha256']} for r in records]))
