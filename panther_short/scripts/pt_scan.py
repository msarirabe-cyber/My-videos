"""Every-frame scan for the panther short (UPDATES 2026-11-27/29). Called from pt_render.py with SCAN=out.json.
Checks: mocap.check per human (self-intersection, joint limits, floor, foot slide), human-vs-panther and human-vs-human
contact (BVH overlap + min distance), panther paws on the ground, panther-vs-panther overlap, camera inside any mesh,
jitter (sign-flipping acceleration) on heads/hands/camera, eye turn limit, heights."""
import bpy, math, json, numpy as np
import mocap, sg_set as SG
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps), vs

def flips(xs, thr_mm):
    """frames where the acceleration flips direction every frame and is above thr (jitter, not intended motion)"""
    X = np.array(xs); D2 = np.diff(X, 2, axis=0); a = np.linalg.norm(D2, axis=1) * 1000; bad = []
    for i in range(1, len(D2) - 1):
        if a[i] > thr_mm and np.dot(D2[i], D2[i - 1]) < 0 and np.dot(D2[i], D2[i + 1]) < 0: bad.append(i + 1)
    return bad, float(a.max()) if len(a) else 0.0

def run(S, cam, F0, F1, out):
    sc = S['sc']; rep = {'frames': 0, 'flagged': [], 'checks': {}, 'info': {}}
    cnt = rep['checks']
    def flag(f, msg, key): rep['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
    humans = [('Jake', S['arm'], S['ms'], S['res'])] + [(v['arm'].name, v['arm'], v['ms'], v['res']) for v in S['vis']]
    # 1. mocap.check per human (whole clip)
    rep['mocap'] = {}
    for nm, arm, ms, res in humans:
        mc = mocap.check(arm, res, obstacles=[], every=1, verbose=False)
        rep['mocap'][nm] = {'self': {k: v[0] for k, v in mc['self'].items()}, 'joints': {k: len(v) for k, v in mc['joints'].items()},
                            'floor': len(mc['floor']), 'slide_cm': mc['slide_cm']}
        for k, v in mc['joints'].items():
            for f in v: flag(f, f'{nm} joint limit {k}', 'joints')
        for k, v in mc['self'].items():
            for f in v[2]: flag(f, f'{nm} self intersection {k} ({v[1]:.1f} cm)', 'self')
        for f, d in mc['floor']: flag(f, f'{nm} below floor {d} cm', 'floor')
    # heights (frame 1, rest-ish standing)
    sc.frame_set(1)
    for nm, arm, ms, res in humans[1:]:
        lo, hi = SG.bounds([o for o in ms if not o.hide_render]); rep['info'][f'height_{nm}'] = round(hi.z - lo.z, 3)
    sc.frame_set(PS_f(4.0))
    lo, hi = SG.bounds([o for o in S['ms'] if not o.hide_render]); rep['info']['height_Jake_standing'] = round(hi.z - lo.z, 3)
    pans = S['pans']
    T = {nm: [] for nm in ('Jake_head', 'Jake_L_Hand', 'Jake_R_Hand', 'cam')}
    mind = {}
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        jt, jv = bvh_of([o for o in S['ms'] if not o.hide_render])
        pt = []
        for i, p in enumerate(pans):
            t, pv = bvh_of(p['ms']); pc = p['arm'].matrix_world @ p['arm'].pose.bones['Bip001 Pelvis'].head
            near = [v for v in pv if (v - pc).length < 3.0]              # the model has a few stray far-off vertices (never visible)
            zmin = min(v.z for v in near)
            if zmin < -0.03: flag(f, f'panther{i} sinks {zmin:.3f}', 'panther_floor')
            if zmin > 0.03: flag(f, f'panther{i} floats {zmin:.3f}', 'panther_floor')
            if t.overlap(jt): flag(f, f'Jake touches panther{i}', 'jake_panther')
            d = min((jt.find_nearest(v)[3] for v in near[::25]), default=9)
            mind[i] = min(mind.get(i, 9), d)
            pt.append(t)
        for i in range(len(pt)):
            for k in range(i + 1, len(pt)):
                if pt[i].overlap(pt[k]): flag(f, f'panther{i} x panther{k}', 'panther_panther')
        vt = [bvh_of([o for o in v['ms'] if not o.hide_render])[0] for v in S['vis']]
        for i in range(len(vt)):
            for k in range(i + 1, len(vt)):
                if vt[i].overlap(vt[k]): flag(f, f'visitor{i} x visitor{k}', 'visitor_visitor')
        cl = cam.matrix_world.translation
        for nm, tr in [('Jake', jt)] + [(f'panther{i}', t) for i, t in enumerate(pt)] + [(f'visitor{i}', t) for i, t in enumerate(vt)]:
            n = tr.find_nearest(cl)
            if n[0] is not None and n[3] < 0.05: flag(f, f'camera inside/too close {nm}', 'camera_inside')
        if cl.z < 0.15: flag(f, 'camera at/under the ground', 'camera_inside')
        for o in bpy.data.objects:                                       # plants / rocks / fence: camera inside their bounds
            if o.type != 'MESH' or o.hide_render or not o.name.split('.')[0].startswith(('pachira', 'shrub', 'fern', 'calathea', 'rock_moss', 'boulder', 'modular', 'street_lamp')): continue
            lp = o.matrix_world.inverted() @ cl; bb = [Vector(c) for c in o.bound_box]
            lo = Vector(map(min, *bb)); hi = Vector(map(max, *bb))
            if all(lo[i] - 0.02 < lp[i] < hi[i] + 0.02 for i in range(3)): flag(f, f'camera inside bounds of {o.name}', 'camera_in_plant')
        arm = S['arm']
        T['Jake_head'].append(np.array(arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head))
        T['Jake_L_Hand'].append(np.array(arm.matrix_world @ arm.pose.bones['CC_Base_L_Hand'].head))
        T['Jake_R_Hand'].append(np.array(arm.matrix_world @ arm.pose.bones['CC_Base_R_Hand'].head))
        T['cam'].append(np.array(cl))
        for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
            pb = arm.pose.bones[e]
            rest = pb.parent.matrix @ (pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local)
            ang = math.degrees(pb.matrix.to_quaternion().rotation_difference(rest.to_quaternion()).angle)
            if ang > 35: flag(f, f'{e} turned {ang:.0f} deg', 'eye_limit')
        rep['frames'] += 1
    rep['info']['min_dist_jake_panther_m'] = {k: round(v, 3) for k, v in mind.items()}
    for nm, xs in T.items():
        bad, mx = flips(xs, 2.0)
        rep['info'][f'accel_max_mm_{nm}'] = round(mx, 2)
        for i in bad: flag(F0 + i, f'jitter {nm}', 'jitter')
    json.dump(rep, open(out, 'w'), indent=1, default=float)
    print('SCAN frames', rep['frames'], 'flagged', len(rep['flagged']), cnt)

def PS_f(t): return int(round(t * 24)) + 1
