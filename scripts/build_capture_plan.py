"""Deterministic 200-scene development plan. Task suggestions are not labels."""
from pathlib import Path
import hashlib, json, random

FILENAMES = [
    '2F-140-flat-overmolded-fingertips.stl', '2F-140-silicone-pad-fingertips.stl',
    '2F-140-v-grooved-fingertips.stl', '2F-85-flat-overmolded-fingertips.stl',
    '2F-85-silicone-pad-fingertips.stl', '2F-85-v-grooved-fingertips.stl',
    'hand-e-aluminum-fingers.stl', 'hand-e-flat-rubber-overmolded-fingertips(1).stl',
    'hand-e-rubber-fingertips.stl', 'hand-e-v-groove-fingertips.stl',
]
SHORT_NAMES = ['2F-140 flat', '2F-140 silicone design', '2F-140 V-groove',
               '2F-85 flat', '2F-85 silicone design', '2F-85 V-groove',
               'Hand-E aluminium design', 'Hand-E flat overmoulded', 'Hand-E rubber design', 'Hand-E V-groove']
MATERIALS = ['PLA', 'Grey resin', 'Flexible 50A']


def build_plan():
    rng = random.Random(20261101)
    tasks = []
    def item(material, design):
        return {'material': material, 'pad_id': f'P{design+1:02}',
                'specimen_id': ['PLA', 'RESIN', 'FLEX'][MATERIALS.index(material)] + f'-P{design+1:02}-A'}
    def add(bg, kind, items, index, instruction=''):
        angle = 'Near overhead: 0-10 degrees from the surface normal'
        if kind == 'failure_search': angle = 'Explore realistic views up to 30 degrees off overhead; keep the contact face up'
        elif items and index % 5 == 4: angle = 'Mild oblique: about 15-25 degrees off overhead'
        tasks.append({'task_id': f'T{len(tasks)+1:03}', 'background': f'B{bg+1}', 'kind': kind,
                      'items': items, 'expected_target_count': len(items), 'camera_angle': angle,
                      'suggested_yaw_degrees': rng.choice(list(range(0,360,45))),
                      'lighting': ['Normal inspection light','Normal inspection light','Slightly changed shadow/light direction'][index%3],
                      'instruction': instruction or 'Place contact faces upward. Randomise position; leave the whole component visible. Keep pads separated.',
                      'scale_hint': 'Single pad: roughly 30-55% of frame width; pairs/triples: whole components visible with margin.',
                      'collection_role': 'development', 'requires_failure': False})
    for bg in range(4):
        add(bg,'negative',[],0,'Empty background: no target pads. Save even if the detector correctly finds nothing.')
        order = list(range(10)); rng.shuffle(order)
        for k,design in enumerate(order):
            for m,material in enumerate(MATERIALS): add(bg,'single',[item(material,design)],k*3+m)
        for k in range(9):
            a = (bg*3+k)%10; b=(a+3+k%3)%10
            mats = [(0,0),(1,1),(2,2),(0,1),(0,1),(0,2),(0,2),(1,2),(1,2)][k]
            add(bg,'pair',[item(MATERIALS[mats[0]],a),item(MATERIALS[mats[1]],b)],k)
        for k in range(3):
            add(bg,'triple',[item(material,(bg*2+k+m*3)%10) for m,material in enumerate(MATERIALS)],k)
        for k in range(4):
            add(bg,'negative',[],k+1,'No target pads. '+('Empty workspace with a realistic shadow.' if k==0 else 'Place related non-target hardware/distractors in view. Do not add a target pad.'))
        for m,material in enumerate(MATERIALS):
            add(bg,'failure_search',[item(material,(bg*2+m+6)%10)],m,
                'Look for a realistic miss, false detection or low confidence. Save a representative scene; if none occurs, record success/no failure found. Do not force blur or hide the whole pad.')
    result = {'schema_version':1,'plan_id':'gripper-dev-200-v1-20261101','seed':20261101,
              'materials':MATERIALS,'backgrounds':['B1','B2','B3','B4'],
              'catalog':[{'pad_id':f'P{i+1:02}','name':name,'filename':filename,'reference':f'pads/P{i+1:02}.png'} for i,(name,filename) in enumerate(zip(SHORT_NAMES,FILENAMES))],
              'assumption':'Ten designs available in each material; verify catalogue against your physical prints and record actual items or skip with a reason.',
              'scope':'Mostly contact-face-up stationary inspection. Ordinary successes and difficult examples. No surface masks required. Not an independent final test.',
              'counts':{'single':120,'pair':36,'triple':12,'negative':20,'failure_search':12},'tasks':tasks}
    result['plan_sha256']=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return result


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    output=root/'android/app/src/main/assets/capture_plan.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(build_plan(),indent=2))
    print(output)
