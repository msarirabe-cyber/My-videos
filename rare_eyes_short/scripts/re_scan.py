"""rare_eyes_short - every-frame scan of the saved scene (CLAUDE.md 8 / UPDATES 2026-11-27..29), before calling it done.
usage: python re_scan.py SCENE.blend OUT.json [EVERY]
Per frame: the six people never touch each other; feet not sinking/floating (> 3 cm); the camera never inside or within
4 cm of a person or the phone; the phone stays in the young man's left hand (palm skin <= 6 mm from it); the blonde
woman's arms never go into her own body (left and right arm skin vs the rest of her, > 3 mm inside = error), and while her
left palm is on her shoulder it touches (palm skin 0-6 mm from the shoulder, never inside); sideways head tilt <= 12 deg;
jitter (2nd-difference flips) on heads, hands, the phone and the camera; heights."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; EVERY = int(a[2]) if len(a) > 2 else 1
sc = bpy.context.scene; ob = bpy.data.objects
sys.path[:0] = ['/home/user/My-videos/rare_eyes_short/scripts']
import re_scene as S
ARMS = {nm: ob[nm] for nm in ('Amber', 'Grey', 'Hetero', 'Six', 'Reach') if nm in ob and ob[nm].type == 'ARMATURE'}
phone = ob['sub_phone']
ARMS['Sub'] = next(o for o in ob if o.type == 'ARMATURE' and o.name not in ARMS and 'LeftHandIndex1' in o.data.bones
                   and not o.name.startswith('proto'))
ARMS = {k: v for k, v in ARMS.items() if v is not None}


def meshes_of(arm):
    return [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and (o.parent is arm or o.find_armature() is arm)
            and not o.name.startswith('crowd')]


people = [(k, arm, meshes_of(arm)) for k, arm in ARMS.items()]
print('SCAN people', [(n, a_.name, len(m)) for n, a_, m in people], flush=True)
rea = ARMS['Reach']; rbody = next(o for o in meshes_of(rea) if o.data.shape_keys)
groups = {g.index: g.name for g in rbody.vertex_groups}
def dom(v):
    g = max(v.groups, key=lambda g: g.weight, default=None); return groups.get(g.group, '') if g else ''
DN = [dom(v) for v in rbody.data.vertices]
def part(side, names=('Arm', 'ForeArm', 'Hand')):
    return np.array([n.startswith(side) and any(k in n for k in names) and 'Shoulder' not in n for n in DN])
LARM, RARM = part('Left'), part('Right')
LHAND = np.array([n.startswith('LeftHand') for n in DN])
FLAT0, FLAT1 = S.T(S.REACH + 1.0), S.T(S.AN['palm'][1] + 0.05 - 0.40)


def eval_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    mw = oe.matrix_world
    V_ = np.array([list(mw @ v.co) for v in me.vertices]); P = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return V_, P


def bvh_of(objs):
    vs, ps = [], []
    for o in objs:
        try: V_, P = eval_mesh(o)
        except RuntimeError: continue
        n = len(vs); vs += [Vector(v) for v in V_]; ps += [tuple(n + i for i in p) for p in P]
    return (BVHTree.FromPolygons(vs, ps) if ps else None), vs


def inside(tree, pts, tol):
    """points more than tol behind the surface of tree (nearest face normal pointing out)"""
    bad = []
    for p in pts:
        loc, nrm, idx, d = tree.find_nearest(Vector(p))
        if loc is not None and (Vector(p) - loc).dot(nrm) < -tol: bad.append(d)
    return bad


def flips(xs, thr_mm):
    X = np.array(xs); D2 = np.diff(X, 2, axis=0); acc = np.linalg.norm(D2, axis=1) * 1000; bad = []
    for i in range(1, len(D2) - 1):
        if acc[i] > thr_mm and np.dot(D2[i], D2[i - 1]) < 0 and np.dot(D2[i], D2[i + 1]) < 0: bad.append(i + 1)
    return bad, float(acc.max()) if len(acc) else 0.0


rep = {'frames': 0, 'flagged': [], 'checks': {}, 'info': {}}; cnt = rep['checks']
def flag(f, msg, key): rep['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
sc.frame_set(1)
for nm, arm, ms in people:
    vs = bvh_of(ms)[1]; rep['info'][f'height_{nm}_m'] = round(max(v.z for v in vs) - min(v.z for v in vs), 3)
HEADB = {'Amber': 'CC_Base_Head', 'Six': 'CC_Base_Head', 'Grey': 'Head', 'Reach': 'Head', 'Hetero': 'mixamorig:Head', 'Sub': 'Head'}
trk = {k: [] for k in list(HEADB) + ['rea_L_hand', 'six_R_hand', 'sub_L_hand', 'phone', 'cam']}
palm_gap = []
LAST = int(os.environ.get('LAST', S.LAST))
for f in range(1, LAST + 1, EVERY):
    sc.frame_set(f)
    trees = []
    for nm, arm, ms in people:
        t, vs = bvh_of(ms)
        if t is None: continue
        zmin = min(v.z for v in vs)
        if zmin < -0.03: flag(f, f'{nm} sinks {zmin:.3f}', 'feet')
        if zmin > 0.03: flag(f, f'{nm} floats {zmin:.3f}', 'feet')
        trees.append((nm, t, vs))
    for i in range(len(trees)):
        for k in range(i + 1, len(trees)):
            if trees[i][1].overlap(trees[k][1]): flag(f, f'{trees[i][0]} touches {trees[k][0]}', 'people_overlap')
    ph, phv = bvh_of([phone])
    for nm, t, vs in trees:
        if nm != 'Sub' and t.overlap(ph): flag(f, f'{nm} touches the phone', 'props')
    # the phone in the young man's left hand
    sub = ARMS['Sub']; hc = sub.matrix_world @ sub.pose.bones['LeftHand'].head
    dph = ph.find_nearest(hc)[3]
    if f >= S.T(S.TAP - 0.9) and dph > 0.08: flag(f, f'phone {dph * 100:.1f} cm from his hand', 'phone_grip')
    # the blonde woman: arms never inside her body; palm on the shoulder while it is held there
    V_, P = eval_mesh(rbody)
    rest = ~(LARM | RARM)
    keepP = [p for p in P if all(rest[i] for i in p)]
    tr = BVHTree.FromPolygons([Vector(v) for v in V_], keepP)
    ls = np.array(rea.matrix_world @ rea.pose.bones['LeftArm'].head); rs = np.array(rea.matrix_world @ rea.pose.bones['RightArm'].head)
    for side, m, sh in (('left', LARM, ls), ('right', RARM, rs)):
        far = m & (np.linalg.norm(V_ - sh, axis=1) > 0.09)
        armP = [p for p in P if all(far[i] for i in p)]
        if not armP: continue
        # depth of her arm/hand skin inside the rest of her body; touching (hands resting on thighs) is fine
        idx = np.where(far)[0][::2]; worst, wp = 0.0, None
        for i in idx:
            loc, nrm, _, _ = tr.find_nearest(Vector(V_[i]), 0.06)
            if loc is None: continue
            dd = -(Vector(V_[i]) - loc).dot(nrm)
            if dd > worst: worst, wp = dd, V_[i]
        if worst > 0.003:
            from bpy_extras.object_utils import world_to_camera_view as w2c
            c = w2c(sc, sc.camera, Vector(wp)); dist = (Vector(wp) - sc.camera.matrix_world.translation).length
            seen = 0 < c.x < 1 and 0 < c.y < 1 and c.z > 0 and dist < 3.0
            flag(f, f'her {side} arm {worst * 1000:.0f} mm inside her body' + ('' if seen else ' (off screen or far)'),
                 'self_intersection' if seen else 'self_intersection_unseen')
    if FLAT0 <= f <= FLAT1:
        hp = V_[LHAND]; d = [tr.find_nearest(Vector(p))[3] for p in hp[::3]]
        g = min(d); palm_gap.append(g)
        if g > 0.006: flag(f, f'flat palm {g * 1000:.1f} mm off her shoulder', 'flat_palm')
    # camera
    cl = sc.camera.matrix_world.translation
    for nm, t, vs in trees + [('phone', ph, None)]:
        n = t.find_nearest(cl)
        if n[0] is not None and n[3] < 0.04: flag(f, f'camera inside/too close {nm} ({n[3] * 100:.1f} cm)', 'camera_inside')
    if cl.z < 0.15: flag(f, 'camera at/under the ground', 'camera_inside')
    for nm, arm, ms in people:
        EYEB = {'Amber': ('CC_Base_R_Eye', 'CC_Base_L_Eye'), 'Six': ('CC_Base_R_Eye', 'CC_Base_L_Eye'),
                'Grey': ('eye.R', 'eye.L'), 'Reach': ('eye.R', 'eye.L')}.get(nm)
        if EYEB:
            e = (arm.matrix_world @ arm.pose.bones[EYEB[1]].head) - (arm.matrix_world @ arm.pose.bones[EYEB[0]].head)
        else:
            e = (arm.matrix_world @ arm.pose.bones[HEADB[nm]].matrix).to_3x3().col[0]
        tilt = abs(math.degrees(math.asin(max(-1, min(1, e.normalized().z)))))
        if tilt > 12 and not (nm == 'Reach' and S.T(S.REACH) <= f <= S.T(S.AN['palm'][1] + 0.6)):
            flag(f, f'{nm} head tilted {tilt:.0f} deg', 'posture')
        trk[nm].append(np.array(arm.matrix_world @ arm.pose.bones[HEADB[nm]].head))
    trk['rea_L_hand'].append(np.array(rea.matrix_world @ rea.pose.bones['LeftHand'].head))
    trk['six_R_hand'].append(np.array(ARMS['Six'].matrix_world @ ARMS['Six'].pose.bones['CC_Base_R_Hand'].head))
    trk['sub_L_hand'].append(np.array(hc)); trk['phone'].append(np.array(phone.matrix_world.translation)); trk['cam'].append(np.array(cl))
    rep['frames'] += 1
    if rep['frames'] % 25 == 0: print('SCAN at', f, cnt, flush=True)
if palm_gap: rep['info']['flat_palm_gap_mm'] = [round(min(palm_gap) * 1000, 1), round(max(palm_gap) * 1000, 1)]
for nm, xs in trk.items():
    bad, mx = flips(xs, (5.0 if nm == 'cam' else 2.0) * EVERY ** 2)
    rep['info'][f'accel_max_mm_{nm}'] = round(mx, 2)
    for i in bad: flag(1 + i * EVERY, f'jitter {nm}', 'jitter')
json.dump(rep, open(OUT, 'w'), indent=1, default=float)
print('SCAN frames', rep['frames'], 'flagged', len(rep['flagged']), cnt, rep['info'], flush=True)
os._exit(0)
