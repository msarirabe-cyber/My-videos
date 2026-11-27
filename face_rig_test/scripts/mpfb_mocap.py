"""Map the MPFB 'default' rig bone names onto mocap.py's canonical (Mixamo) names.
Call patch() once before mocap.apply on an MPFB default rig."""
import sys
sys.path.insert(0, '/home/user/My-videos/mocap')
import mocap

MAP = {'root': 'Hips', 'spine05': 'Spine', 'spine03': 'Spine1', 'spine01': 'Spine2',
       'neck01': 'Neck', 'head': 'Head'}
for s, S in (('L', 'Left'), ('R', 'Right')):
    MAP.update({f'clavicle.{s}': S + 'Shoulder', f'upperarm01.{s}': S + 'Arm',
                f'lowerarm01.{s}': S + 'ForeArm', f'wrist.{s}': S + 'Hand',
                f'upperleg01.{s}': S + 'UpLeg', f'lowerleg01.{s}': S + 'Leg',
                f'foot.{s}': S + 'Foot'})
    for f, F in enumerate(('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'), 1):
        for k in (1, 2, 3):
            MAP[f'finger{f}-{k}.{s}'] = f'{S}Hand{F}{k}'

_orig = mocap.canonical
def canonical(name):
    if name in MAP:
        return MAP[name]
    if name.endswith(('.L', '.R')) or name[:4] in ('spin', 'neck', 'root', 'head'):
        return name          # other MPFB bones: never alias them
    return _orig(name)

def patch():
    mocap.canonical = canonical
    return mocap
