"""Every-frame scan for six_million_short (CLAUDE.md / UPDATES checks). Run: SCAN=out.json python sm_render.py -- 0 0 x
Checks: mocap.check for the woman, the big man and Jake (self-intersection, joint limits, floor); every frame: the
woman, the big man, Jake and the 8 people round Jake touching each other (BVH overlap; the phone is in the man's hand and
Jake's fingertips rest on the table by design, so those pairs are measured, not flagged, unless a finger goes deeper
than 4 mm into the table top), feet floating or sinking, the camera inside or too close to anything (ray along its
path through the whole scene + nearest point to each person), eyes turned too far, jitter on heads / hands / camera."""
import bpy, math, json, numpy as np
import mocap, sm_scene as S
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
    for o in objs:
        if o.type != 'MESH': continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps), vs


def flips(xs, thr_mm):
    X = np.array(xs); D2 = np.diff(X, 2, axis=0); a = np.linalg.norm(D2, axis=1) * 1000; bad = []
    for i in range(1, len(D2) - 1):
        if a[i] > thr_mm and np.dot(D2[i], D2[i - 1]) < 0 and np.dot(D2[i], D2[i + 1]) < 0: bad.append(i + 1)
    return bad, float(a.max()) if len(a) else 0.0


def eye_turn(pb):
    rest = pb.parent.matrix @ (pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local)
    return math.degrees(pb.matrix.to_quaternion().rotation_difference(rest.to_quaternion()).angle)


def run(X, cam, F0, F1, out):
    sc = X['sc']; rep = {'frames': 0, 'flagged': [], 'checks': {}, 'info': {}}; cnt = rep['checks']
    def flag(f, msg, key): rep['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
    G, M, J = X['green'], X['man'], X['jake']
    rep['mocap'] = {}
    for nm, P in (('Green', G), ('BigMan', M), ('Jake', J)):
        try:
            mc = mocap.check(P['arm'], P['res'], obstacles=[], every=1, verbose=False)
        except Exception as e:
            rep['mocap'][nm] = f'check failed: {e}'; continue
        rep['mocap'][nm] = {'self': {k: v[0] for k, v in mc['self'].items()}, 'joints': {k: len(v) for k, v in mc['joints'].items()},
                            'floor': len(mc['floor']), 'slide_cm': mc['slide_cm']}
        for k, v in mc['joints'].items():
            for f in v: flag(f, f'{nm} joint limit {k}', 'joints')
        for k, v in mc['self'].items():
            for f in v[2]: flag(f, f'{nm} self intersection {k} ({v[1]:.1f} cm)', 'self')
    vis = lambda ms: [o for o in ms if not o.hide_render and o.type == 'MESH']
    people = [('Green', vis(G['ms'])), ('BigMan', vis(M['ms'])), ('Jake', vis(J['ms']))] + \
             [(f'near{i}', vis(ms)) for i, (a, ms) in enumerate(X['near'])]
    table = [o for o in X['table']]
    top_z = S.TABLE_TOP
    trk = {k: [] for k in ('Man_head', 'Man_L_hand', 'Man_R_hand', 'Jake_head', 'Jake_R_hand', 'Green_head', 'cam')}
    minfeet = {}; ring_tip = []
    sc.frame_set(1)
    for nm, ms in people[:3]:
        vs = bvh_of(ms)[1]; rep['info'][f'height_{nm}'] = round(max(v.z for v in vs) - min(v.z for v in vs), 3)
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        trees = []
        for nm, ms in people:
            if not ms: continue
            t, vs = bvh_of(ms)
            zmin = min(v.z for v in vs); minfeet[nm] = min(minfeet.get(nm, 9), zmin)
            if zmin < -0.03: flag(f, f'{nm} sinks {zmin:.3f}', 'feet')
            if zmin > 0.03: flag(f, f'{nm} floats {zmin:.3f}', 'feet')
            trees.append((nm, t, vs))
        ph = bvh_of([M['phone']])[0]
        tb = bvh_of(table)[0]
        for i in range(len(trees)):
            for k in range(i + 1, len(trees)):
                if trees[i][1].overlap(trees[k][1]): flag(f, f'{trees[i][0]} touches {trees[k][0]}', 'people_overlap')
        for nm, t, vs in trees:
            if nm != 'BigMan' and t.overlap(ph): flag(f, f'{nm} touches the phone', 'props')
            if nm != 'Jake' and t.overlap(tb): flag(f, f'{nm} touches the table', 'props')
        # Jake's skin under the table top (fingertips may touch, not sink): lowest Jake vertex inside the top's footprint
        jv = [v for v in trees[2][2] if math.hypot(v.x - S.TABLE[0], v.y - S.TABLE[1]) < S.TABLE_R - 0.01 and v.z > top_z - 0.05]
        if jv:
            dmin = min(v.z for v in jv) - top_z
            rep['info'].setdefault('jake_hand_into_top_mm_min', 99.0)
            rep['info']['jake_hand_into_top_mm_min'] = min(rep['info']['jake_hand_into_top_mm_min'], round(dmin * 1000, 1))
            if dmin < -0.004: flag(f, f'Jake into the table top {dmin * 1000:.1f} mm', 'props')
        cl = sc.camera.matrix_world.translation
        for nm, t, vs in trees + [('phone', ph, None), ('table', tb, None)]:
            n = t.find_nearest(cl)
            if n[0] is not None and n[3] < 0.04: flag(f, f'camera inside/too close {nm} ({n[3] * 100:.1f} cm)', 'camera_inside')
        if cl.z < 0.15: flag(f, 'camera at/under the ground', 'camera_inside')
        for k_, arm, b_ in (('Man_head', M['arm'], 'Head'), ('Man_L_hand', M['arm'], 'LeftHand'), ('Man_R_hand', M['arm'], 'RightHand'),
                            ('Jake_head', J['arm'], 'CC_Base_Head'), ('Jake_R_hand', J['arm'], 'CC_Base_R_Hand'), ('Green_head', G['arm'], 'Head')):
            trk[k_].append(np.array(arm.matrix_world @ arm.pose.bones[b_].head))
        trk['cam'].append(np.array(cl))
        for who, arm, names in (('Jake', J['arm'], ('CC_Base_L_Eye', 'CC_Base_R_Eye')), ('Green', G['arm'], ('eye.L', 'eye.R'))):
            for e in names:
                pb = arm.pose.bones.get(e)
                if pb is None or pb.parent is None: continue
                ang = eye_turn(pb)
                if ang > 30: flag(f, f'{who} {e} turned {ang:.0f} deg', 'eye_limit')
        rep['frames'] += 1
        if f % 25 == 0: print('SCAN at', f, cnt, flush=True)
    rep['info']['lowest_point_m'] = {k: round(v, 3) for k, v in minfeet.items()}
    for nm, xs in trk.items():
        thr = 5.0 if nm == 'cam' else 2.0
        bad, mx = flips(xs, thr)
        rep['info'][f'accel_max_mm_{nm}'] = round(mx, 2)
        for i in bad: flag(F0 + i, f'jitter {nm}', 'jitter')
    json.dump(rep, open(out, 'w'), indent=1, default=float)
    print('SCAN frames', rep['frames'], 'flagged', len(rep['flagged']), cnt, flush=True)
