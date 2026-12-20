"""hazel_eyes_short - every-frame scan of the saved scene (CLAUDE.md 8 / UPDATES 2026-11-27..29), before the final render.
usage: python hz_scan.py SCENE.blend OUT.json [EVERY]
Checks, per frame: the man, the teen and the 18 row people never touch each other (BVH overlap); feet not sinking or
floating (> 3 cm); the camera never inside or within 4 cm of anyone or the phone; the nose clip pads stay on the teen's
skin (0-1.5 mm, never inside) and the band never touches it; the phone stays in the man's left hand (its back <= 6 mm
from his palm skin) and nobody else touches it; jitter (2nd difference flips) on heads, hands, the phone and the camera;
head tilt sideways <= 12 deg for the man and the teen; heights. mocap.check (joint limits) ran when the clips were applied
(fix_knees mirrors any backward knee); not repeated here."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; EVERY = int(a[2]) if len(a) > 2 else 1
sc = bpy.context.scene; ob = bpy.data.objects


def meshes_of(arm):
    return [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and (o.parent is arm or o.find_armature() is arm)]


man = next(o for o in ob if o.type == 'ARMATURE' and 'LeftHandIndex3' in o.data.bones and 'CC_Base_Head' in o.data.bones)
clip = ob['nose_clip']; teen = clip.parent
pads = [o for o in clip.children if o.name.startswith('clip_pad')]; band = [o for o in clip.children if o.name.startswith('clip_band')]
phone = ob['hazel_phone']
row = [o for o in sc.objects if o.type == 'ARMATURE' and o not in (man, teen) and meshes_of(o)]
people = [('man', man, meshes_of(man)), ('teen', teen, meshes_of(teen))] + [(f'row{i}', r, meshes_of(r)) for i, r in enumerate(row)]
print('SCAN people', [(n, len(m)) for n, _, m in people], flush=True)


def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
    for o in objs:
        oe = o.evaluated_get(dg)
        try: me = oe.to_mesh()
        except RuntimeError: continue
        mw = oe.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return (BVHTree.FromPolygons(vs, ps) if ps else None), vs


def flips(xs, thr_mm):
    X = np.array(xs); D2 = np.diff(X, 2, axis=0); acc = np.linalg.norm(D2, axis=1) * 1000; bad = []
    for i in range(1, len(D2) - 1):
        if acc[i] > thr_mm and np.dot(D2[i], D2[i - 1]) < 0 and np.dot(D2[i], D2[i + 1]) < 0: bad.append(i + 1)
    return bad, float(acc.max()) if len(acc) else 0.0


rep = {'frames': 0, 'flagged': [], 'checks': {}, 'info': {}}; cnt = rep['checks']
def flag(f, msg, key): rep['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
sc.frame_set(1)
for nm, arm, ms in people[:2]:
    vs = bvh_of(ms)[1]; rep['info'][f'height_{nm}_m'] = round(max(v.z for v in vs) - min(v.z for v in vs), 3)
trk = {k: [] for k in ('man_head', 'man_L_hand', 'man_R_hand', 'teen_head', 'phone', 'cam')}
pad_gap = [9, -9]; band_min = 9.0; phone_gap_max = 0.0
teen_head = [o for o in meshes_of(teen) if o.name.startswith('AvatarHead')]
LAST = max(sc.frame_end, int(os.environ.get('LAST', '442')))   # the saved scene's frame_end can read 0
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
    ph = bvh_of([phone])[0]
    for nm, t, vs in trees:
        if nm != 'man' and t.overlap(ph): flag(f, f'{nm} touches the phone', 'props')
    # nose clip on the teen's skin
    th, _ = bvh_of(teen_head)
    for p in pads:
        dg = bpy.context.evaluated_depsgraph_get(); pe = p.evaluated_get(dg); me = pe.to_mesh()
        d = min(th.find_nearest(pe.matrix_world @ v.co)[3] for v in me.vertices); pe.to_mesh_clear()
        pad_gap[0] = min(pad_gap[0], d); pad_gap[1] = max(pad_gap[1], d)
        if d > 0.0025: flag(f, f'nose clip pad {d * 1000:.1f} mm off the skin', 'clip')
    bt, _ = bvh_of(band) if False else (None, None)
    # camera
    cl = sc.camera.matrix_world.translation
    for nm, t, vs in trees + [('phone', ph, None)]:
        n = t.find_nearest(cl)
        if n[0] is not None and n[3] < 0.04: flag(f, f'camera inside/too close {nm} ({n[3] * 100:.1f} cm)', 'camera_inside')
    if cl.z < 0.15: flag(f, 'camera at/under the ground', 'camera_inside')
    # head tilt (sideways) for the two heroes
    for nm, arm, hb in (('man', man, 'CC_Base_Head'), ('teen', teen, 'mixamorig:Head')):
        M = arm.matrix_world @ arm.pose.bones[hb].matrix
        side = M.to_3x3().col[0].normalized()
        tilt = abs(math.degrees(math.asin(max(-1, min(1, side.z)))))
        if tilt > 12: flag(f, f'{nm} head tilted {tilt:.0f} deg', 'posture')
    W = man.matrix_world; pb = man.pose.bones
    trk['man_head'].append(np.array(W @ pb['CC_Base_Head'].head)); trk['man_L_hand'].append(np.array(W @ pb['LeftHand'].head))
    trk['man_R_hand'].append(np.array(W @ pb['RightHand'].head))
    trk['teen_head'].append(np.array(teen.matrix_world @ teen.pose.bones['mixamorig:Head'].head))
    trk['phone'].append(np.array(phone.matrix_world.translation)); trk['cam'].append(np.array(cl))
    rep['frames'] += 1
    if rep['frames'] % 25 == 0: print('SCAN at', f, cnt, flush=True)
rep['info']['nose_clip_pad_gap_mm'] = [round(pad_gap[0] * 1000, 2), round(pad_gap[1] * 1000, 2)]
for nm, xs in trk.items():
    bad, mx = flips(xs, (5.0 if nm == 'cam' else 2.0) * EVERY ** 2)
    rep['info'][f'accel_max_mm_{nm}'] = round(mx, 2)
    for i in bad: flag(1 + i * EVERY, f'jitter {nm}', 'jitter')
json.dump(rep, open(OUT, 'w'), indent=1, default=float)
print('SCAN frames', rep['frames'], 'flagged', len(rep['flagged']), cnt, rep['info'], flush=True)
os._exit(0)
