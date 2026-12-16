"""Every-frame scan for blue_eyes_short (CLAUDE.md / UPDATES checks). Called from be_render.py with SCAN=out.json.
Checks: mocap.check for Jake, the green-eyed woman and the subscriber (self-intersection, joint limits, floor);
every frame: those three and the row of 9 touching each other (BVH overlap), feet floating or sinking, the camera
inside a person or under the ground, eyes turned too far (eye close-ups aim the eyes at the lens), jitter on heads /
hands / camera; crowd spot spacing; heights. The subscriber's add-on hair is left out of the body-overlap test with
her own body (it sits on her scalp by design) but is in the test against everyone else and the camera."""
import bpy, math, json, numpy as np
import mocap, be_scene as S
from mathutils.bvhtree import BVHTree


def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
    for o in objs:
        oe = o.evaluated_get(dg)
        if o.type != 'MESH': continue
        me = oe.to_mesh(); mw = oe.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps), vs


def flips(xs, thr_mm):
    X = np.array(xs); D2 = np.diff(X, 2, axis=0); a = np.linalg.norm(D2, axis=1) * 1000; bad = []
    for i in range(1, len(D2) - 1):
        if a[i] > thr_mm and np.dot(D2[i], D2[i - 1]) < 0 and np.dot(D2[i], D2[i + 1]) < 0: bad.append(i + 1)
    return bad, float(a.max()) if len(a) else 0.0


def bone_pos(arm, name, tail=False):
    pb = arm.pose.bones.get(name)
    if pb is None: return None
    return arm.matrix_world @ (pb.tail if tail else pb.head)


def eye_turn(pb):
    rest = pb.parent.matrix @ (pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local)
    return math.degrees(pb.matrix.to_quaternion().rotation_difference(rest.to_quaternion()).angle)


def run(X, cam, F0, F1, out):
    sc = X['sc']; rep = {'frames': 0, 'flagged': [], 'checks': {}, 'info': {}}
    cnt = rep['checks']
    def flag(f, msg, key): rep['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
    J, G, B = X['jake'], X['green'], X['blonde']
    rep['mocap'] = {}
    Gy = X.get('guy')
    for nm, P in (('Jake', J), ('Green', G), ('Subscriber', B)) + ((('Guy', Gy),) if Gy else ()):
        mc = mocap.check(P['arm'], P['res'], obstacles=[], every=1, verbose=False)
        rep['mocap'][nm] = {'self': {k: v[0] for k, v in mc['self'].items()}, 'joints': {k: len(v) for k, v in mc['joints'].items()},
                            'floor': len(mc['floor']), 'slide_cm': mc['slide_cm']}
        for k, v in mc['joints'].items():
            for f in v: flag(f, f'{nm} joint limit {k}', 'joints')
        for k, v in mc['self'].items():
            for f in v[2]: flag(f, f'{nm} self intersection {k} ({v[1]:.1f} cm)', 'self')
        for f, d in mc['floor']: flag(f, f'{nm} below floor {d} cm', 'floor')
    for key in ('c50', 'c100', 'plaza'):
        pts = []
        for o in X.get(key, []):
            try: pts.append(o.matrix_world.translation.copy())
            except Exception: pass
        close = 0
        for i in range(len(pts)):
            for k in range(i + 1, len(pts)):
                if ((pts[i] - pts[k]).to_2d()).length < 0.40: close += 1
        rep['info'][f'crowd_{key}'] = len(pts); rep['info'][f'crowd_{key}_pairs_closer_40cm'] = close
        if close: flag(0, f'{key}: {close} crowd pairs closer than 40 cm', 'crowd_spacing')
    body_b = [B['body']]
    people = [('Jake', J['arm'], J['ms']), ('Green', G['arm'], G['ms']), ('Subscriber', B['arm'], body_b)] + \
             [(f'row{i}', a, ms) for i, (a, ms) in enumerate(X['row'])] + ([('Guy', Gy['arm'], Gy['ms'])] if Gy else [])
    hair = [h for h in B['hair'] if h.type == 'MESH']
    sc.frame_set(1)
    for nm, arm, ms in people[:3]:
        vs = bvh_of(ms)[1]
        rep['info'][f'height_{nm}'] = round(max(v.z for v in vs) - min(v.z for v in vs), 3)
    trk = {k: [] for k in ('Guy_head', 'Guy_L_hand', 'Guy_R_hand', 'Jake_head', 'Jake_L_hand', 'Jake_R_hand', 'Green_head', 'Sub_head', 'Sub_L_hand', 'Sub_R_hand', 'cam')}
    minfeet = {}
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        trees = []
        for nm, arm, ms in people:
            vis = [o for o in ms if not o.hide_render]
            if not vis: continue
            t, vs = bvh_of(vis)
            zmin = min(v.z for v in vs); minfeet[nm] = min(minfeet.get(nm, 9), zmin)
            if zmin < -0.03: flag(f, f'{nm} sinks {zmin:.3f}', 'feet')
            if zmin > 0.03: flag(f, f'{nm} floats {zmin:.3f}', 'feet')
            trees.append((nm, t))
        if hair:
            trees.append(('SubscriberHair', bvh_of(hair)[0]))
        if Gy: trees.append(('GuyPhone', bvh_of([Gy['phone']])[0]))      # held in his hand by design: camera test only
        for i in range(len(trees)):
            for k in range(i + 1, len(trees)):
                a_, b_ = trees[i][0], trees[k][0]
                if {a_, b_} == {'Subscriber', 'SubscriberHair'} or {a_, b_} == {'Guy', 'GuyPhone'}: continue
                if trees[i][1].overlap(trees[k][1]): flag(f, f'{a_} touches {b_}', 'people_overlap')
        cl = cam.matrix_world.translation
        for nm, t in trees:
            n = t.find_nearest(cl)
            if n[0] is not None and n[3] < 0.05: flag(f, f'camera inside/too close {nm}', 'camera_inside')
            if n[0] is not None and nm in ('Guy', 'GuyPhone') and n[3] < 0.15:
                ins = (n[0] - cl).dot(n[1]) > 0          # nearest face's normal points away from the camera: inside
                ga = Gy['arm']; bn = min(ga.pose.bones, key=lambda b: ((ga.matrix_world @ ((b.head + b.tail) / 2)) - n[0]).length).name
                rep['info'].setdefault('cam_near_guy', []).append([f, nm, round(n[3] * 100, 1), 'INSIDE' if ins else 'outside', bn])
        if cl.z < 0.15: flag(f, 'camera at/under the ground', 'camera_inside')
        a = J['arm']
        trk['Jake_head'].append(np.array(bone_pos(a, 'CC_Base_Head')))
        trk['Jake_L_hand'].append(np.array(bone_pos(a, 'CC_Base_L_Hand')))
        trk['Jake_R_hand'].append(np.array(bone_pos(a, 'CC_Base_R_Hand')))
        trk['Green_head'].append(np.array(bone_pos(G['arm'], 'Head')))
        trk['Sub_head'].append(np.array(bone_pos(B['arm'], 'Head')))
        trk['Sub_L_hand'].append(np.array(bone_pos(B['arm'], 'LeftHand')))
        trk['Sub_R_hand'].append(np.array(bone_pos(B['arm'], 'RightHand')))
        trk['cam'].append(np.array(cl))
        if Gy:
            for k_, b_ in (('Guy_head', 'Head'), ('Guy_L_hand', 'LeftHand'), ('Guy_R_hand', 'RightHand')):
                trk[k_].append(np.array(bone_pos(Gy['arm'], b_)))
        else:
            for k_ in ('Guy_head', 'Guy_L_hand', 'Guy_R_hand'): trk[k_].append(None)
        for who, arm, names in (('Jake', a, ('CC_Base_L_Eye', 'CC_Base_R_Eye')), ('Green', G['arm'], ('eye.L', 'eye.R')),
                                ('Subscriber', B['arm'], ('eye.L', 'eye.R'))):
            for e in names:
                pb = arm.pose.bones.get(e)
                if pb is None or pb.parent is None: continue
                ang = eye_turn(pb)
                if ang > 30: flag(f, f'{who} {e} turned {ang:.0f} deg', 'eye_limit')
        rep['frames'] += 1
        if f % 50 == 0: print('SCAN at', f, cnt, flush=True)
    rep['info']['lowest_point_m'] = {k: round(v, 3) for k, v in minfeet.items()}
    for nm, xs in trk.items():
        if any(x is None or x.shape == () for x in xs): continue
        thr = 5.0 if nm == 'cam' else 2.0
        bad, mx = flips(xs, thr)
        rep['info'][f'accel_max_mm_{nm}'] = round(mx, 2)
        for i in bad: flag(F0 + i, f'jitter {nm}', 'jitter')
    json.dump(rep, open(out, 'w'), indent=1, default=float)
    print('SCAN frames', rep['frames'], 'flagged', len(rep['flagged']), cnt, flush=True)
