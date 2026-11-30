"""Whole-station preview STL and two S5 build plates; millimetres."""
from pathlib import Path
import hashlib,json,zipfile
import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parents[1]
OUT=ROOT/'05_S5_PRINT_SET';OUT.mkdir(exist_ok=True)
REF=ROOT/'03_REFERENCE'
scene=trimesh.load(REF/'SHARED_HEAD_ASSEMBLY.glb',force='scene')
parts=[trimesh.load_mesh(REPO/'hardware/gantry_station_v12/04_ASSEMBLY_PINS/REFERENCE_FRAME_WITH_PINS_NOT_FOR_PRINT.stl')]
for name in scene.graph.nodes_geometry:
    if name.startswith('EXISTING_'):continue
    transform,g=scene.graph[name];m=scene.geometry[g].copy();m.apply_transform(transform);m.apply_scale(1000);parts.append(m)
assembly=trimesh.util.concatenate(parts)
assembly_path=REF/'FULL_STATION_WITH_CAMERA_SCANNER_NOT_FOR_PRINT.stl'
assembly.export(assembly_path)

def load(i):
    m=trimesh.load_mesh(next((ROOT/'01_PRINT').glob(f'{i:02d}_*.stl')))
    m.apply_translation(-m.bounds[0]);return m
def moved(i,x,y):
    m=load(i);m.apply_translation([x,y,0]);return m

plates=[('S5_PLATE_01_SHARED_BASE.stl',[load(1)]),
        ('S5_PLATE_02_OTHER_FIVE_PARTS.stl',[moved(6,0,0),moved(2,0,116),moved(3,238,0),moved(4,194,54),moved(5,194,108)])]
report=[]
for filename,seq in plates:
    for m in seq:assert m.is_watertight and m.is_winding_consistent and m.volume>0
    for i,a in enumerate(seq):
        for b in seq[i+1:]:assert np.any(np.minimum(a.bounds[1,:2],b.bounds[1,:2])-np.maximum(a.bounds[0,:2],b.bounds[0,:2])<=0),'parts overlap'
    combined=trimesh.util.concatenate(seq);dims=combined.extents
    assert np.all(dims+[10,10,0]<=[330,240,300]),(filename,dims)
    combined.export(OUT/filename)
    reread=trimesh.load_mesh(OUT/filename)
    assert reread.is_watertight and reread.is_winding_consistent
    report.append({'file':filename,'printed_objects':len(seq),'dimensions_mm':dims.round(3).tolist(),'with_5mm_brim_mm':(dims+[10,10,0]).round(3).tolist(),'slicer_run':False})
(OUT/'VALIDATION.json').write_text(json.dumps({'nominal_S5_bed_mm':[330,240,300],'plates':report,'assembly_preview_dimensions_mm':assembly.extents.round(3).tolist(),'assembly_is_multibody_reference_only':True},indent=2)+'\n')
(OUT/'READ_ME_FIRST.txt').write_text('''UL TIMAKER S5 - SHARED INSPECTION HEAD V2

Print PLATE 01 once and PLATE 02 once: six new mount parts in total.
The complete station STL is only for viewing. Do not slice/print it.
Your existing frame and pins are shown in it; they do not need reprinting.
Camera, scanner envelope and metal fasteners are also reference geometry.

In Cura select UltiMaker S5, import each plate separately at 100% scale (mm),
centre the group and preserve the supplied orientations and relative spacing.
Choose Print Sequence: All at Once. Do not use One at a Time.
Check your selected extruder profile and its actual allowed build area.
Both plates fit the nominal 330 x240 x300 mm envelope with a 5 mm brim.

PLA starting settings: 0.20 mm layer height, 6 walls, 8 top/bottom layers.
For the structural base, underside keeper and scanner panel use 100% infill.
For the three camera parts use 50% infill if desired (per-model Cura settings).
Use your filament's temperature profile. Preview bridges, nut pockets and bores;
add local supports only where required. Keep supports out of mating surfaces.
Supports/brims and printer-specific settings are NOT baked into these STLs.
These are arranged geometry files, not sliced G-code or a validated Cura project.

Print the optional fit coupons first, check the real hardware and follow the
assembly guide and inert-dummy load/creep test before fitting the real scanner.
See the included README.md, BOM.csv and LOAD_TEST.md.
The scanner in the preview is a dimension envelope, not detailed OEM CAD.
'''.replace('UL TIMAKER','ULTIMAKER'))
out=REPO/'outputs/inspection-head-v2-2026-11-30/final';out.mkdir(parents=True,exist_ok=True)
import ast
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import proj3d
source=(ROOT/'04_SOURCE/render_head.py').read_text()
for node in ast.parse(source).body:
    if isinstance(node,ast.FunctionDef) and node.name in ['draw_mesh','depth_render','save']:
        exec(ast.get_source_segment(source,node))
fig=plt.figure(figsize=(12,6),facecolor='white')
for j,(name,seq) in enumerate(plates):
    ax=fig.add_subplot(1,2,j+1,projection='3d');ax.view_init(elev=60,azim=-65);ax.set_proj_type('ortho')
    for m in seq:draw_mesh(ax,m,color=np.array([.22,.45,.36]))
    ax.set_xlim(0,330);ax.set_ylim(0,240);ax.set_zlim(0,100);ax.set_box_aspect([330,240,100]);ax.set_axis_off()
    ax.set_title(['Plate 1: shared base','Plate 2: remaining five parts'][j],fontsize=14,color='#203b35')
fig.suptitle('UltiMaker S5: two print plates, six new parts',fontsize=20,weight='bold',color='#203b35')
fig.text(.06,.06,'Supplied bed orientations preserved. Nominal bed check only; preview supports and brim in Cura.',fontsize=10,color='#52646d')
save(fig,'S5_TWO_PLATES_PREVIEW.png')
target=out/'S5-two-print-plates-and-full-assembly.zip'
entries={f'S5_PRINT_SET/{p.name}':p for p in OUT.iterdir() if p.is_file()}
entries['ASSEMBLY_PREVIEW_DO_NOT_PRINT/'+assembly_path.name]=assembly_path
for n in ['BOM.csv','LOAD_TEST.md']:entries[n]=ROOT/n
for p in (ROOT/'02_FIT_CHECK').glob('*.stl'):entries['OPTIONAL_FIT_TESTS/'+p.name]=p
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for path,p in sorted(entries.items()):z.write(p,path)
    z.writestr('README.md','# S5 print set\n\nPrint both files in S5_PRINT_SET once each. The assembly STL in ASSEMBLY_PREVIEW_DO_NOT_PRINT is for viewing only.\n\n[Full assembly instructions and settings](https://github.com/Komil-jon/gripper-pads-inspection/blob/main/hardware/inspection_head_v2/README.md)\n\nRead S5_PRINT_SET/READ_ME_FIRST.txt before importing into Cura. These files have not been sliced.\n')
with zipfile.ZipFile(target) as z:assert z.testzip() is None
print(json.dumps(report,indent=2));print('Preview STL:',assembly_path);print('S5 pack:',target)
