"""Package the new head plus its exact rebuild/reference dependencies, not old prints."""
from pathlib import Path
import hashlib,zipfile

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[1]
assert (ROOT/'VALIDATION.json').exists() and (ROOT/'INSTALLATION_AUDIT.json').exists()
own=sorted(p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='SHA256SUMS.txt')
(ROOT/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(ROOT).as_posix()+'\n' for p in own))
files=own+[ROOT/'SHA256SUMS.txt']
v1=REPO/'hardware/camera_mount_c920_v1'
files += [v1/'04_SOURCE'/n for n in ['build_mount.py','parameters.json','fetch_camera.py']]
files += sorted(p for p in (v1/'05_CAMERA_REFERENCE').iterdir() if p.is_file())
files += sorted((v1/'02_FIT_CHECK').glob('*.stl'))
v7=REPO/'hardware/gantry_station_v7/02_ALL_INDIVIDUAL_PRINTABLE_STLS'
files += [v7/n for n in ['TOP_BRIDGE_LEFT_HALF.stl','TOP_BRIDGE_RIGHT_HALF.stl','CENTRE_SPLICE_PLATE_FRONT.stl','CENTRE_SPLICE_PLATE_BACK.stl']]
files += [REPO/'hardware/gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl',
          REPO/'hardware/gantry_station_v12/04_ASSEMBLY_PINS/REFERENCE_FRAME_WITH_PINS_NOT_FOR_PRINT.stl',
          REPO/'hardware/gantry_station_v12/04_ASSEMBLY_PINS/build_pins.py',
          REPO/'hardware/gantry_station_v12/04_ASSEMBLY_PINS/PIN_INVENTORY.csv']
assert all(p.is_file() for p in files)
bundle='C920-scanCONTROL-shared-head-v2'
start='''C920 + scanCONTROL shared PLA head V2 - 30 November 2026

Start: hardware/inspection_head_v2/README.md
Print only: hardware/inspection_head_v2/01_PRINT
Fit tests: hardware/inspection_head_v2/02_FIT_CHECK

Six required printed objects. Choose the six individual parts OR the three
combined plates; do not print both routes. The common base needs an S5.
The other plates fit the nominal UM3 bed; check the actual slicer profile.

The scanner envelope, camera reference and existing frame are NOT new parts
to print. The other hardware folders are included only to preserve source
credit and let the V2 generator reproduce its reference and clearance checks.

STL/STEP units: mm. GLB units: metres.
This is a digital prototype, not a physically tested load rating.
Use the fit coupons and inert-dummy load/creep procedure before the real scanner.

Editable CAD, hardware list, assembly guide and load-test record are included.
To rebuild, install inspection_head_v2/04_SOURCE/requirements.txt and run its
generator from this extracted folder, following the README commands.
The original community camera model retains its MIT licence and source credit.
'''
entries={p.relative_to(REPO).as_posix():p.read_bytes() for p in files}
entries['START_HERE.txt']=start.encode()
entries['BUNDLE_SHA256SUMS.txt']=''.join(hashlib.sha256(data).hexdigest()+'  '+path+'\n' for path,data in sorted(entries.items())).encode()
out=REPO/'outputs/inspection-head-v2-2026-11-30/final';out.mkdir(parents=True,exist_ok=True)
target=out/'C920-scanCONTROL-shared-head-v2-print-and-CAD.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for path,data in sorted(entries.items()):z.writestr(bundle+'/'+path,data)
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    for path,data in entries.items():assert z.read(bundle+'/'+path)==data,path
print(target)
print(f'{len(entries)} files; {target.stat().st_size:,} bytes; archive verified')
