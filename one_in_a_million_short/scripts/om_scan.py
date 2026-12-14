"""Every-frame scan for One in a million (UPDATES: jitter, heights, joints, intersections, hand contact, feet).
Called from om_render.py with SCAN=out.json. Checks: mocap.check for Jake and the woman (self-intersection, joint
limits, floor), every frame: Jake / woman / row-of-5 / back-5 people touching each other (BVH overlap), feet floating or
sinking, the phone in the woman's left hand (finger contact), her right index on the button at the tap, camera inside a
person or under the ground, jitter on heads / hands / camera, crowd spots too close together, heights."""
import bpy, math, json, numpy as np
import mocap, om_scene as S
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world; n = len(vs)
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


def run(X, cam, F0, F1, out):
    sc = X['sc']; rep = {'frames': 0, 'flagged': [], 'checks': {}, 'info': {}}
    cnt = rep['checks']
    def flag(f, msg, key): rep['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
    J, Wm, near, ph = X['jake'], X['woman'], X['near'], X['phone']
    rep['mocap'] = {}
    for nm, P in (('Jake', J), ('Woman', Wm)):
        mc = mocap.check(P['arm'], P['res'], obstacles=[], every=1, verbose=False)
        rep['mocap'][nm] = {'self': {k: v[0] for k, v in mc['self'].items()}, 'joints': {k: len(v) for k, v in mc['joints'].items()},
                            'floor': len(mc['floor']), 'slide_cm': mc['slide_cm']}
        for k, v in mc['joints'].items():
            for f in v: flag(f, f'{nm} joint limit {k}', 'joints')
        for k, v in mc['self'].items():
            for f in v[2]: flag(f, f'{nm} self intersection {k} ({v[1]:.1f} cm)', 'self')
        for f, d in mc['floor']: flag(f, f'{nm} below floor {d} cm', 'floor')
    # crowd spots (static instances): nobody standing inside anyone else
    pts = [o.matrix_world.translation.copy() for o in X.get('crowd', [])]
    close = 0
    for i in range(len(pts)):
        for k in range(i + 1, len(pts)):
            if ((pts[i] - pts[k]).to_2d()).length < 0.40: close += 1
    rep['info']['crowd'] = len(pts); rep['info']['crowd_pairs_closer_40cm'] = close
    if close: flag(0, f'{close} crowd pairs closer than 40 cm', 'crowd_spacing')
    people = [('Jake', J['arm'], J['ms']), ('Woman', Wm['arm'], Wm['ms'])] + [(f'near{i}', a, ms) for i, (a, ms) in enumerate(near)]
    sc.frame_set(1)
    for nm, arm, ms in people:
        vs = bvh_of([o for o in ms])[1]
        rep['info'][f'height_{nm}'] = round(max(v.z for v in vs) - min(v.z for v in vs), 3)
    trk = {k: [] for k in ('Jake_head', 'Jake_L_hand', 'Jake_R_hand', 'Woman_head', 'Woman_R_index', 'cam')}
    tap0, tap1 = S.T(S.TAP - 0.02), S.T(S.TAP + 0.15)
    hold0 = S.T(11.6)
    tipnames = [f'LeftHand{n}3' for n in ('Index', 'Middle', 'Ring', 'Pinky')]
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
        for i in range(len(trees)):
            for k in range(i + 1, len(trees)):
                if trees[i][1].overlap(trees[k][1]): flag(f, f'{trees[i][0]} touches {trees[k][0]}', 'people_overlap')
        # phone: fingers of the left hand on it while she holds it up, right index on the button at the tap
        if f >= hold0:
            pt, _ = bvh_of([ph['phone']])
            ds = [pt.find_nearest(bone_pos(Wm['arm'], n, tail=True))[3] for n in tipnames if bone_pos(Wm['arm'], n) is not None]
            if ds and min(ds) > 0.03: flag(f, f'left fingers off the phone ({min(ds) * 100:.1f} cm)', 'hand_contact')
            if tap0 <= f <= tap1:
                tip = bone_pos(Wm['arm'], 'RightHandIndex3', tail=True)
                d = (tip - ph['button'].matrix_world.translation).length if tip is not None else 9
                if d > 0.02: flag(f, f'index tip {d * 100:.1f} cm from the button at the tap', 'hand_contact')
        cl = cam.matrix_world.translation
        for nm, t in trees:
            n = t.find_nearest(cl)
            if n[0] is not None and n[3] < 0.05: flag(f, f'camera inside/too close {nm}', 'camera_inside')
        if cl.z < 0.15: flag(f, 'camera at/under the ground', 'camera_inside')
        a = J['arm']
        trk['Jake_head'].append(np.array(bone_pos(a, 'CC_Base_Head')))
        trk['Jake_L_hand'].append(np.array(bone_pos(a, 'CC_Base_L_Hand')))
        trk['Jake_R_hand'].append(np.array(bone_pos(a, 'CC_Base_R_Hand')))
        trk['Woman_head'].append(np.array(bone_pos(Wm['arm'], 'Head')))
        trk['Woman_R_index'].append(np.array(bone_pos(Wm['arm'], 'RightHandIndex3', tail=True)))
        trk['cam'].append(np.array(cl))
        for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
            pb = a.pose.bones.get(e)
            if pb is None: continue
            rest = pb.parent.matrix @ (pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local)
            ang = math.degrees(pb.matrix.to_quaternion().rotation_difference(rest.to_quaternion()).angle)
            if ang > 35: flag(f, f'{e} turned {ang:.0f} deg', 'eye_limit')
        rep['frames'] += 1
        if f % 50 == 0: print('SCAN at', f, cnt, flush=True)
    rep['info']['lowest_point_m'] = {k: round(v, 3) for k, v in minfeet.items()}
    for nm, xs in trk.items():
        thr = 5.0 if nm == 'cam' else 2.0
        bad, mx = flips(xs, thr)
        rep['info'][f'accel_max_mm_{nm}'] = round(mx, 2)
        for i in bad: flag(F0 + i, f'jitter {nm}', 'jitter')
    json.dump(rep, open(out, 'w'), indent=1, default=float)
    print('SCAN frames', rep['frames'], 'flagged', len(rep['flagged']), cnt)
