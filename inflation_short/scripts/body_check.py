"""Scripted checks (CLAUDE.md 8 / 10.11) for every character in every shot: floor, props, self-intersection, joints, foot slide."""
import sys, json, importlib.util
sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from lib import *
import mocap
shot = sys.argv[sys.argv.index('--') + 1]
SC = {'s01': 'shot01', 's02': 'shot02'}
def load(name):
    spec = importlib.util.spec_from_file_location(name, VID + '/scenes/%s.py' % name)
    m = importlib.util.module_from_spec(spec); sys.argv = ['x']; spec.loader.exec_module(m); return m
if shot in SC:
    m = load(SC[shot]); S = m.build(samples=1)
    pairs = [(S['king'], S['rk'])] + [(c, c['res']) for c in S['line']] if shot == 's01' else list(zip(S['chars'], S['res']))
else:
    mod = 'throne' if shot in ('s03', 's04', 's05', 's13') else 'court' if shot in ('s06','s07','s08','s09','s10','s11','s12','s18') else 'modern'
    m = load(mod)
    S = m.build(samples=1, shot=shot) if mod == 'throne' else m.build(shot, samples=1)
    pairs = [(S['king'], S['rk'])] if mod == 'throne' else [(c, c['res']) for c in S['chars']]
props = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.name.split('.')[0] in
         ('table', 'Mattress') or o.name.startswith(('Stall_Stall_Planks', 'Stall_Stall_0'))]
out = {}
for o in bpy.data.objects:      # the checker counts base vertices: disable topology-changing modifiers on clothing
    for md in getattr(o, 'modifiers', []):
        if md.type in ('SUBSURF', 'SOLIDIFY'): md.show_viewport = False
for c, r in pairs:
    rep = mocap.check(c['arm'], r, obstacles=props, every=3, verbose=False)
    short = {k: (v if not isinstance(v, (list, dict)) else (len(v) if isinstance(v, list) else {kk: (len(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()})) for k, v in rep.items()}
    out[c['name']] = short

    if rep['floor']: print('FLOORDETAIL', c['name'], rep['floor'][:6], 'floor_z', round(r.floor_z, 3), flush=True)
print('CHECK', shot, json.dumps(out, default=str))
