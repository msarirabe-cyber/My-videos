"""scripted frame checks (CLAUDE.md 8 / 10.11): python checks.py -- build/full.blend build/anim.pkl
floor / self-intersection / joint limits (mocap.check), pole through the body, grips touching the pole,
roller on the floor, feet sliding."""
import bpy, sys, os, pickle, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO + '/mocap'); sys.path.insert(0, HERE)
import mocap
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); d = pickle.load(open(a[1], 'rb'))
every = int(a[2]) if len(a) > 2 else 2
arm = bpy.data.objects['Fool']; sc = bpy.context.scene
NF = sc.frame_end
T = mocap.Target(arm)


class R: pass
res = R(); res.T = T; res.M = d['M']; res.hips = d['hips']; res.rad = None; res.info = {}; res.frames = (1, NF); res.floor_z = 0.0
print('=== mocap.check (floor, self, joints)')
rep = mocap.check(arm, res, obstacles=[], every=every, verbose=True)
lay = d['lay']
P = mocap.target_fk(T, d['M'], d['hips'])
# feet sliding while planted (toe/foot heads below 4 cm and slow)
print('=== feet')
for s in ('Left', 'Right'):
    j = T.map[s + 'Foot']; z = P[:, j, 2]; v = np.r_[0, np.linalg.norm(np.diff(P[:, j, :2], axis=0), axis=1)]
    cuts = {int(t * 30) + 1 for t in (1.70, 3.52, 5.87, 7.65, 9.16, 10.67, 12.77)}
    bad = [f + 1 for f in range(1, NF) if z[f] < z.min() + 0.02 and v[f] > 0.006 and (f + 1) not in cuts]
    print(f'  {s} foot sliding >6 mm/frame while planted: {len(bad)} frames', bad[:12])
    print(f'  {s} ankle height min/max {z.min():.3f} {z.max():.3f}')
# grips and pole vs body
print('=== pole / grips')
body = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('LP')]
bad_pole, grip_gap = [], []
for f in range(1, NF + 1, every):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(body[0], dg)
    mw = body[0].matrix_world; mwi = mw.inverted()
    ax = lay['a'][f - 1]; u = lay['u'][f - 1]
    worst = 0
    for t in np.linspace(0.45, 1.58, 40):
        p = Vector(tuple(ax + u * t)); lp = mwi @ p
        loc, nrm, _, dist = tree.find_nearest(lp)
        if loc is None: continue
        dw = (mw @ loc - p).length
        inside = (lp - loc).dot(nrm) < 0
        if inside or dw < 0.0125 - 0.002:
            # inside the body: only bad away from the hands
            hR = np.array(arm.matrix_world @ arm.pose.bones['hand.R'].head); hL = np.array(arm.matrix_world @ arm.pose.bones['hand.L'].head)
            if min(np.linalg.norm(np.array(p) - hR), np.linalg.norm(np.array(p) - hL)) > 0.17:
                worst = max(worst, 0.0125 + (dw if inside else -dw))
    if worst > 0.005: bad_pole.append((f, round(worst * 100, 1)))
    if lay['hold'][f - 1] > 0.5:
        for s, dk in (('R', 'dR'), ('L', 'dL')):
            g = ax + u * lay[dk][f - 1]
            m1 = np.array(arm.matrix_world @ arm.pose.bones['middle1.' + s].head)
            dd = np.linalg.norm(np.cross(m1 - ax, u))
            if dd > 0.06: grip_gap.append((f, s, round(dd * 100, 1)))
print('  pole inside the body (cm):', len(bad_pole), bad_pole[:20])
print('  knuckles far from the pole (>6 cm):', len(grip_gap), grip_gap[:20])
r_on_floor = [f for f in range(1, NF + 1) if lay['hold'][f - 1] > 0.5 and abs(lay['a'][f - 1][2] - 0.029) > 0.002 and not (10.67 * 30 < f < 12.77 * 30 + 1)]
print('  roller off the floor while on the floor:', len(r_on_floor))
print('CHECKS DONE')
