"""scripted checks for every actor (floor, props, self-intersection, joints, foot slide):
python check.py <report.json>"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
from build import mocap, F
d = build.build(res=(270, 480), samples=1)
O = bpy.data.objects
def objs(*names):
    return [O[n] for n in names if n in O]
def prefix(p):
    return [o for o in O if o.name.startswith(p) and o.type == 'MESH']
couch = objs('Object_30', 'Object_7')
plan = {
    'bw': prefix('win_') + prefix('wall_R'),
    'bf': [], 'bc': objs('hug_pillow'),
    'bt': objs('Object_16', 'TV'),
    'bl': objs('duffel_bag', 'Object_12'),
    'dad': prefix('tread_') + prefix('riser_') + objs('newel'),
    'mom': [],
    'kid': prefix('tread_') + prefix('riser_') + objs('newel'),
    'ci': couch + objs('Object_12'),
    'co': [],
}
vis = {'bw': (0, 2.5), 'bf': (1.6, 4.05), 'bt': (3.55, 5.0), 'bl': (4.6, 8.75), 'bc': (8.4, 23.5),
       'dad': (12.9, 23.5), 'mom': (12.9, 23.5), 'kid': (12.9, 23.5), 'co': (16.8, 19.0), 'ci': (18.7, 23.5)}
out = {}
for k, c in d['A'].items():
    res = c.res if hasattr(c, 'res') else None
    if res is None: continue
    a, b = vis[k]
    f0, f1 = res.frames
    res.frames = (max(f0, F(a)), min(f1, F(b)))
    if res.frames[0] > res.frames[1]:
        res.frames = (f0, f0 + 1)
    res.floor_z = res.holder.matrix_world.translation.z
    print('=== CHECK', k, res.frames)
    bpy.context.scene.frame_set(res.frames[0])
    rep = mocap.check(c.arm, res, obstacles=plan.get(k, []), every=2)
    res.frames = (f0, f1)
    out[k] = {kk: (vv if not isinstance(vv, dict) else {a2: (b2 if not isinstance(b2, list) else b2[:12]) for a2, b2 in vv.items()}) for kk, vv in rep.items()}
    out[k]['floor'] = rep['floor'][:12]
# lying on the couch: lowest body point (over the seat) vs the seat surface (0.62-0.64)
import numpy as np
for k in ('bf', 'bc'):
    c = d['A'][k]; lows = []
    for f in range(F(9.8) if k == 'bc' else F(2.0), F(23.4), 15):
        bpy.context.scene.frame_set(f)
        pts = build.chars.mesh_points([o for o in c.meshes if o.visible_get()])
        sel = pts[(pts[:, 0] > 0.75) & (pts[:, 0] < 3.1) & (pts[:, 1] > -1.17) & (pts[:, 1] < -0.4)]
        if len(sel): lows.append((f, round(float(sel[:, 2].min()), 3)))
    print('COUCH', k, lows)
    out[k + '_couch_low'] = lows
json.dump(out, open(sys.argv[-1], 'w'), indent=1, default=str)
print('CHECK DONE')
