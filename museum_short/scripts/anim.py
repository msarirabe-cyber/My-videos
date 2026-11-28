"""Animation for the museum short (CMU mocap per shot, hard cuts between shots as PROMPT.md asks) +
IK acting layers + face + cameras. Opens build/museum.blend, writes build/museum_anim.blend.
~/bvenv/bin/python anim.py"""
import os, sys, math, json, numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import mocap, rig, grip, fool_face, gallery
from mocap import target_fk, rot_axis, slerp_mats, swing, two_bone_ik, leg_ik
from mathutils import Vector, Matrix, Quaternion

FPS = 30
CUTS = [0.0, 2.05, 3.70, 4.50, 5.95, 8.40, 10.45, 12.95, 15.50, 16.85, 19.70]
NF = int(round(19.70 * FPS))          # 591
UP = np.array([0, 0, 1.0])


def F(t): return int(round(t * FPS)) + 1
def frames(i): return F(CUTS[i - 1]), (F(CUTS[i]) - 1 if i < 10 else NF)
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def hvec(h): h = math.radians(h); return np.array([math.sin(h), -math.cos(h), 0.0])
def sm(x, s): return mocap.smooth(x, s, axis=0) if s > 0 else x
fr = np.arange(1, NF + 1); TT = (fr - 1) / FPS
def ins(i): a, b = frames(i); return ((fr >= a) & (fr <= b)).astype(float)
def win(t0, t1, r0=0.25, r1=0.25):
    """1 between t0..t1 with eased ramps (seconds)"""
    return ease((TT - t0) / max(r0, 1e-3)) * (1 - ease((TT - t1) / max(r1, 1e-3)))


C = gallery.CENTER
PAINT_C = np.array([12.37, 4.002, 1.20])        # canvas centre (build.py PC)
BENCH_C = np.array([13.077, -1.59]); BENCH_AX = np.array([0.906, 0.423]); SEAT_Z = 0.6024
bench_n = np.array([-BENCH_AX[1], BENCH_AX[0]])          # across the bench
FACE_SIDE = -bench_n if (np.array([C.x, C.y]) - BENCH_C) @ (-bench_n) > 0 else bench_n   # sit facing the room centre
H4 = math.degrees(math.atan2(FACE_SIDE[0], -FACE_SIDE[1]))
DOOR = np.array([16.15, 0.0])

# guard plan: (clip, clip start s, speed, hips xy, heading)
PLAN = {
    1: ('idle_standing', 2.0, 0.9, (9.45, 1.75), 58),
    2: ('idle_standing', 3.85, 0.9, (9.45, 1.75), 58),
    3: ('idle_standing', 5.3, 0.9, (9.45, 1.75), 58),
    4: ('sit_down_get_up', 1.75, 0.42, tuple(BENCH_C + FACE_SIDE * 0.10), H4),
    5: ('idle_still', 3.0, 0.9, (12.30, 2.30), 180),
    6: ('idle_still', 5.2, 0.9, (12.30, 2.30), 180),
    7: ('idle_standing', 7.0, 0.9, (12.45, 3.60), 180),
    8: ('idle_standing', 10.0, 0.9, (11.50, 3.30), -12),
    9: ('walk', 0.4, 0.78, (13.35, 0.48), 80),
    10: ('idle_standing', 12.0, 0.9, (13.35, 0.48), 79),
}


def shot_motion(arm, i, plan):
    clip, st, sp, at, hd = plan[i]
    f0, f1 = frames(i); n = f1 - f0 + 1
    seq = mocap.Sequence(fps=FPS); seq.add(clip, start=st, end=st + (n + 2) / FPS * sp, speed=sp, blend=0.0)
    res = mocap.apply(arm, seq, start_frame=1, at=at, heading=hd)
    M, H = res.M, res.hips
    if len(M) < n:
        k = n - len(M); M = np.concatenate([M, np.repeat(M[-1:], k, 0)]); H = np.concatenate([H, np.repeat(H[-1:], k, 0)])
    M, H = M[:n].copy(), H[:n].copy()
    H[:, :2] += np.array(at) - H[0, :2]
    return res.T, M, H


def body_axes(T, M, H):
    P = target_fk(T, M, H)
    r = P[:, T.map['RightUpLeg']] - P[:, T.map['LeftUpLeg']]; r[:, 2] = 0; r = norm(r)
    return P, r, np.cross(UP[None], r)


def arm_ik_pole(T, M, hips, side, target, pole_dir, w):
    P = target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    tgt = wr * (1 - w[:, None]) + target * w[:, None]
    hint = el + pole_dir * 0.5
    hint = hint * w[:, None] + (el + (el - (sh + wr) / 2) * 2.0) * (1 - w[:, None])
    new_el, new_wr = two_bone_ik(sh, el, wr, tgt, hint)
    M = M.copy()
    R1 = swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh); wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = swing(wr1 - el1, new_wr - el1)
    for j in [ia] + rig.descendants(T, ia): M[:, j] = R1 @ M[:, j]
    for j in [ie] + rig.descendants(T, ie): M[:, j] = R2 @ M[:, j]
    return M


def set_hand(T, M, side, Rnew, w):
    ih = T.map[side + 'Hand']
    R = slerp_mats(M[:, ih], Rnew, w)
    D = R @ np.swapaxes(M[:, ih], -1, -2)
    M[:, ih] = R
    for j in rig.descendants(T, ih): M[:, j] = D @ M[:, j]
    return M


def spine_pitch(T, M, H, deg):
    P, r, fw = body_axes(T, M, H)
    for bone, share in (('Spine', 0.35), ('Spine1', 0.35), ('Spine2', 0.3)):
        ib = T.j(bone)
        if ib is None: continue
        R = rot_axis(r, np.radians(deg * share))
        for j in [ib] + rig.descendants(T, ib): M[:, j] = R @ M[:, j]
    return M


def hand_rot(T, side, f, palm):
    """world rotation of the Fool's hand bone (M convention) that points the fingers along f
    (wrist -> middle knuckle) with the palm facing `palm`. Rest frame from his finger bones."""
    s = side[0]; ih = T.map[side + 'Hand']
    h = T.H[ih]; m1 = T.H[T.bi['middle1.' + s]]; i1 = T.H[T.bi['index1.' + s]]; p1 = T.H[T.bi['pinky1.' + s]]
    Y0 = m1 - h; Y0 = Y0 / np.linalg.norm(Y0)
    TH0 = i1 - p1; TH0 = TH0 - Y0 * (TH0 @ Y0); TH0 /= np.linalg.norm(TH0)
    P0 = np.cross(TH0, Y0) if s == 'R' else np.cross(Y0, TH0)
    f = np.asarray(f, float); f = f / np.linalg.norm(f)
    pa = np.asarray(palm, float); pa = pa - f * (pa @ f); pa /= np.linalg.norm(pa)
    th = np.cross(f, pa) if s == 'R' else np.cross(pa, f)
    B = np.stack([f, th, pa], 1); B0 = np.stack([Y0, TH0, P0], 1)
    return B @ B0.T @ T.R[ih]


# ---------------------------------------------------------------------------------- build the guard
def guard_body(arm, plan, extra=None):
    Ms, Hs = [], []
    for i in range(1, 11):
        T, M, H = shot_motion(arm, i, plan)
        Ms.append(M); Hs.append(H)
    M = np.concatenate(Ms); H = np.concatenate(Hs)
    assert len(M) == NF, len(M)
    # smooth every bone a little inside each shot (no jitter), never across a cut
    for i in range(1, 11):
        a, b = frames(i)
        q = mocap.mat_to_quat(M[a - 1:b].reshape(-1, 3, 3)).reshape(b - a + 1, -1, 4)
        q = q * np.sign(np.sum(q * q[:1], axis=-1, keepdims=True) + 1e-9)
        sgm = 1.2 if i == 4 else (2.0 if i == 9 else 2.2)
        q = sm(q, sgm); q /= np.linalg.norm(q, axis=-1, keepdims=True)
        M[a - 1:b] = mocap.quat_to_mat(q.reshape(-1, 4)).reshape(b - a + 1, -1, 3, 3)
        H[a - 1:b] = sm(H[a - 1:b], sgm)
    M = rig.limit_neck(T, M, 10.0)
    return T, M, H


def acting_layers(T, M, H):
    yaw = np.zeros(NF); pitch = np.zeros(NF)
    # 2: proud - chest up + chin up at "security guard" (2.40-3.6)
    k2 = win(2.40, 9.0, 0.35, 0.1) * ins(2)
    M = spine_pitch(T, M, H, -5.0 * k2)
    pitch += -7 * k2
    # 4: bored slump, head tips back on the yawn (4.85-5.6)
    k4 = ins(4)
    M = spine_pitch(T, M, H, 9.0 * k4)
    pitch += k4 * (6 - 15 * win(4.85, 5.55, 0.3, 0.3))
    # 5: looks up a little at the painting (faces at ~1.69 m, eyes ~1.64 m, 1.3 m away)
    pitch += ins(5) * -3
    # 6: head tilts (<= 8 deg roll is done as yaw+pitch here: small), then slow nod on "mistake" (9.76)
    nod = np.where((TT > 9.70) & (TT < 10.25), 8 * np.sin(np.pi * (TT - 9.70) / 0.55) ** 2, 0)
    pitch += ins(6) * (-4 + nod); yaw += ins(6) * 6 * win(8.55, 9.6, 0.3, 0.3)
    # 7: looks at the pen in the pocket then at the canvas
    look_down = win(10.45, 11.25, 0.01, 0.3)
    pitch += ins(7) * (30 * look_down - 2)
    # 8: proud nod (13.6-14.1), chin up
    nod8 = np.where((TT > 13.55) & (TT < 14.15), 7 * np.sin(np.pi * (TT - 13.55) / 0.6) ** 2, 0)
    pitch += ins(8) * (-6 + nod8)
    M = spine_pitch(T, M, H, ins(8) * -3.0)
    # 9: sad - head down, shoulders forward
    pitch += ins(9) * 22
    M = spine_pitch(T, M, H, ins(9) * 7.0)
    M = rig.head_layer(T, M, H, sm(yaw, 2), sm(pitch, 2))
    return M


def seated_legs(T, M, H):
    """shot 4: hips on the 0.6 m bench seat, legs stretched forward, heels flat on the floor"""
    a, b = frames(4)
    sl = slice(a - 1, b)
    P, r, fw = body_axes(T, M, H)
    # lift the pelvis so the seat of the trousers rests on the bench (measured on the mesh later)
    return M, H


def hands_behind_back(T, M, H, w, back=0.0, sides=('Right', 'Left')):
    P, r, fw = body_axes(T, M, H)
    hip = P[:, T.map['Hips']]
    if not isinstance(w, dict): w = {s: w for s in sides}
    for side, sg in (('Right', 1), ('Left', -1)):
        if side not in w: continue
        tgt = hip - fw * (0.245 + back) + r * sg * (0.055 + back * 0.4) + UP * 0.06
        pole = norm(r * sg * 0.9 - fw * 0.4 - UP * 0.2)
        M = arm_ik_pole(T, M, H, side, tgt, pole, w[side])
        # palm toward the body's back, fingers down
        P2 = target_fk(T, M, H)
        ih = T.map[side + 'Hand']
        f_dir = norm(-UP[None] * 0.85 - fw * 0.1 + 0 * r)
        Rn = np.stack([hand_rot(T, side, f_dir[k], fw[k] * 1.0) for k in range(NF)])
        M = set_hand(T, M, side, Rn, w[side])
    return M


HIP_N = {}


def hands_on_hips(T, M, H, w, out=0.0):
    P, r, fw = body_axes(T, M, H)
    hip = P[:, T.map['Hips']]
    for side, sg in (('Right', 1), ('Left', -1)):
        tgt = hip + r * sg * (0.215 + out) + UP * 0.135 + fw * 0.012
        pole = norm(r * sg * 0.95 - fw * 0.3)
        M = arm_ik_pole(T, M, H, side, tgt, pole, w)
        # fingers forward-down along the hip, palm on the hip
        if side in HIP_N:
            nb = HIP_N[side]          # (r, fw, up) components of the hip surface normal
            palm = norm(-(r * nb[0] + fw * nb[1] + UP * nb[2]))
        else:
            palm = -r * sg
        f_dir = norm(fw * 0.85 - UP * 0.4); f_dir = norm(f_dir - palm * np.sum(f_dir * palm, 1, keepdims=True))
        Rn = np.stack([hand_rot(T, side, f_dir[k], palm[k]) for k in range(NF)])
        M = set_hand(T, M, side, Rn, w)
    return M


def finger_on_chin(T, M, H, w, chin_off):
    """right hand up, curled index finger resting under the chin (thinking)"""
    P, r, fw = body_axes(T, M, H)
    ihd = T.map['Head']
    head = P[:, ihd]
    Rh = M[:, ihd] @ T.R[ihd].T
    chin = head + np.einsum('fij,j->fi', Rh, chin_off)
    # hand in front of the face, straight index finger pointing back to the chin
    f_dir = norm(UP * 0.92 + fw * 0.30)
    palm = norm(-r * 0.95 - fw * 0.2)
    tgt = chin + fw * 0.035 - f_dir * 0.17
    pole = norm(-UP * 0.9 + r * 0.45 + fw * 0.1)
    M = arm_ik_pole(T, M, H, 'Right', tgt, pole, w)
    Rn = np.stack([hand_rot(T, 'Right', f_dir[k], palm[k]) for k in range(NF)])
    M = set_hand(T, M, 'Right', Rn, w)
    return M





def abduct(T, M, H, side, ang_deg):
    """lift the whole arm away from the body (about the body's forward axis at the shoulder), deg per frame"""
    P, r, fw = body_axes(T, M, H)
    sg = 1 if side == 'Right' else -1
    R = rot_axis(fw, np.radians(-sg * np.asarray(ang_deg, float)))
    ia = T.map[side + 'Arm']
    for j in [ia] + rig.descendants(T, ia): M[:, j] = R @ M[:, j]
    return M


def level_posture(T, M, H, max_tilt=3.0, max_roll=4.5):
    """shoulder line within max_tilt deg of level (counter-roll of the upper spine) and the head's side
    roll within max_roll deg (counter-roll of neck/head) - CLAUDE.md 10.3 / UPDATES staging A1-A2"""
    P, r, fw = body_axes(T, M, H)
    sh = P[:, T.map['RightArm']] - P[:, T.map['LeftArm']]
    tilt = np.degrees(np.arcsin(np.clip(sh[:, 2] / np.linalg.norm(sh, axis=1), -1, 1)))
    corr = -(tilt - np.clip(tilt, -max_tilt, max_tilt))
    corr = sm(corr, 2.0)
    for bone, share in (('Spine1', 0.5), ('Spine2', 0.5)):
        ib = T.j(bone)
        if ib is None: continue
        R = rot_axis(fw, np.radians(corr * share * -1))
        for j in [ib] + rig.descendants(T, ib): M[:, j] = R @ M[:, j]
    P, r, fw = body_axes(T, M, H)
    ih = T.map['Head']
    rr = T.H[T.map['RightArm']] - T.H[T.map['LeftArm']]; rr /= np.linalg.norm(rr)
    D = M[:, ih] @ T.R[ih].T
    hr = np.einsum('fij,j->fi', D, rr)
    roll = np.degrees(np.arcsin(np.clip(hr[:, 2], -1, 1)))
    corr = sm(-(roll - np.clip(roll, -max_roll, max_roll)), 2.0)
    hf = np.cross(UP[None], hr); hf = norm(hf)
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.map[bone]
        R = rot_axis(hf, np.radians(corr * share * -1))
        for j in [ib] + rig.descendants(T, ib): M[:, j] = R @ M[:, j]
    return M, tilt, roll


def arm_masks(lab):
    def side_of(n):
        base = n.split('.')[0]
        if base in ('upper_arm', 'forearm', 'hand') or base.rstrip('123') in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            return n[-1]
        return None
    return np.array([side_of(n) for n in lab], dtype=object)


# ---------------------------------------------------------------------------------- helpers on the real mesh
def mesh_labels(obj):
    gi = {g.index: g.name for g in obj.vertex_groups}
    return np.array([gi[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else '' for v in obj.data.vertices], dtype=object)


def eval_co(obj):
    dg = bpy.context.evaluated_depsgraph_get(); e = obj.evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    mw = np.array(e.matrix_world); e.to_mesh_clear()
    return co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]


HAND_R = ('hand.R', 'index1.R', 'index2.R', 'index3.R', 'middle1.R', 'middle2.R', 'middle3.R', 'ring1.R', 'ring2.R', 'ring3.R',
          'pinky1.R', 'pinky2.R', 'pinky3.R', 'thumb1.R', 'thumb2.R', 'thumb3.R')


def min_gap(A, B):
    from scipy.spatial import cKDTree
    d, _ = cKDTree(B).query(A); return float(d.min())


RELAX = {'Index': (12, 14, 8), 'Middle': (15, 17, 10), 'Ring': (18, 20, 12), 'Pinky': (22, 24, 14), 'Thumb': (6, 6, 6)}
THINK = {'Index': (6, 10, 6), 'Middle': (55, 62, 38), 'Ring': (58, 66, 40), 'Pinky': (60, 66, 40), 'Thumb': (12, 12, 10)}
HIPS_F = {'Index': (8, 10, 6), 'Middle': (8, 10, 6), 'Ring': (10, 12, 8), 'Pinky': (12, 14, 8), 'Thumb': (4, 4, 4)}
BACK_F = {'Index': (22, 26, 14), 'Middle': (26, 30, 16), 'Ring': (30, 34, 18), 'Pinky': (34, 38, 20), 'Thumb': (10, 10, 10)}


def finger_quats(G, curls, side='R'):
    """local quaternions of the finger bones for a curl set (pose-independent)"""
    grip.SD = side; grip.SIDE = 'Right' if side == 'R' else 'Left'; grip.HAND = 'hand.' + side
    grip.FN = lambda finger, k: f'{finger.lower()}{k}.{side}'
    grip.pose_fingers(G, curls)
    out = {}
    for fname in curls:
        for k in (1, 2, 3):
            pb = G.pose.bones.get(f'{fname.lower()}{k}.{side}')
            if pb: out[pb.name] = Quaternion(pb.rotation_quaternion)
    grip.SD = 'R'; grip.SIDE = 'Right'; grip.HAND = 'hand.R'; grip.FN = lambda finger, k: f'{finger.lower()}{k}.R'
    return out


def key_fingers(G, timeline):
    """timeline: list of (frame, side, {bone: quat}); replaces the finger bones' mocap fcurves with these keys"""
    act = G.animation_data.action
    names = set(bn for _, _, Q in timeline for bn in Q)
    for fc in list(act.fcurves):
        for bn in names:
            if fc.data_path == f'pose.bones["{bn}"].rotation_quaternion' or fc.data_path == f'pose.bones["{bn}"].rotation_euler':
                act.fcurves.remove(fc); break
    last = {}
    for f, side, Q in sorted(timeline, key=lambda x: x[0]):
        for bn, q in Q.items():
            pb = G.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
            q = Quaternion(q)
            if bn in last and last[bn].dot(q) < 0: q.negate()
            last[bn] = q
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=f, group='fingers')


def pen_pose(tip, zdir, palm_hint):
    """4x4 world matrix of the pen: tip at `tip`, local +Z (tip->button) along zdir, x perpendicular to the palm"""
    z = Vector(zdir).normalized(); x = Vector(palm_hint).cross(z).normalized(); y = z.cross(x)
    return Matrix.Translation(Vector(tip)) @ Matrix((x, y, z)).transposed().to_4x4()


def lerp_m(A, B, t):
    la, ra, _ = A.decompose(); lb, rb, _ = B.decompose()
    return Matrix.Translation(la.lerp(lb, t)) @ ra.slerp(rb, t).to_matrix().to_4x4()


# ---------------------------------------------------------------------------------- cameras
def cam_keys(cam, poses):
    """poses: list per frame (loc, target, lens)"""
    for f, (loc, tgt, lens) in enumerate(poses, start=1):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    # euler continuity
    act = cam.animation_data.action
    for fc in act.fcurves:
        if fc.data_path == 'rotation_euler':
            prev = None
            for kp in fc.keyframe_points:
                if prev is not None:
                    while kp.co[1] - prev > math.pi: kp.co[1] -= 2 * math.pi
                    while kp.co[1] - prev < -math.pi: kp.co[1] += 2 * math.pi
                prev = kp.co[1]
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def mv(t, t0, t1):
    """eased 0..1 for a move between t0 and t1 (fast start, soft landing)"""
    x = np.clip((t - t0) / (t1 - t0), 0, 1); return 1 - (1 - x) ** 3 if x < 1 else 1.0


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum.blend'))
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, NF; sc.render.fps = FPS
    G = bpy.data.objects['Guard']; body = bpy.data.objects['Fool.body']
    lab = mesh_labels(body)
    T, M, H = guard_body(G, PLAN)
    gd = json.load(open(os.path.join(HERE, '..', 'data', 'grip.json')))
    tg = 10.45          # shot 7 opens with the pen just out of the pocket, already in the writing grip
    QR = {k: finger_quats(G, v) for k, v in (('relax', RELAX), ('think', THINK), ('hips', HIPS_F), ('back', BACK_F),
                                               ('grip', {k2: tuple(v2) for k2, v2 in gd['curls'].items()}), ('open', {'Index': (-4, 0, 0), 'Middle': (-4, 0, 0), 'Ring': (0, 4, 2), 'Pinky': (2, 6, 4), 'Thumb': (-8, 0, 0)}))}
    QL = {k: finger_quats(G, v, 'L') for k, v in (('relax', RELAX), ('hips', HIPS_F), ('back', BACK_F))}
    tl = []
    def put(t, side, nm): tl.append((F(t) if isinstance(t, float) else t, side, (QR if side == 'R' else QL)[nm]))
    for sd in ('R', 'L'):
        put(1, sd, 'back'); put(frames(3)[1], sd, 'back'); put(frames(4)[0], sd, 'relax'); put(frames(4)[1], sd, 'relax')
        put(frames(5)[0], sd, 'back')
        put(frames(8)[0], sd, 'back'); put(frames(8)[1], sd, 'back')
        put(frames(9)[0], sd, 'relax'); put(NF, sd, 'relax')
    put(frames(6)[1], 'R', 'back')
    put(frames(7)[0], 'R', 'grip'); put(frames(7)[1], 'R', 'grip')
    put(frames(7)[1], 'L', 'back'); put(frames(7)[0], 'R', 'relax')
    def write(Mx):
        mocap.write_action(T, Mx, H, 1, 'guard'); key_fingers(G, tl)
    M = acting_layers(T, M, H)
    W_BACK = {'Right': ins(1) + ins(2) + ins(3) + ins(5) + ins(6) + ins(8), 'Left': ins(1) + ins(2) + ins(3) + ins(5) + ins(6) + ins(7) + ins(8)}
    M_pre_back = M.copy()
    M = hands_behind_back(T, M, H, W_BACK)
    P, r, fw = body_axes(T, M, H)

    # ---------------- shot 4: sit ON the bench (measure the seat of the trousers on the mesh)
    a4, b4 = frames(4)
    write(M)
    butt = np.isin(lab, ['Hips', 'pelvis.L', 'pelvis.R', 'thigh.L', 'thigh.R'])
    dz = np.zeros(NF)
    for it in range(2):
        for f in range(a4, b4 + 1, 3):
            sc.frame_set(f); co = eval_co(body)[butt]
            rel = co[:, :2] - BENCH_C
            on = (np.abs(rel @ BENCH_AX) < 0.95) & (np.abs(rel @ bench_n) < 0.32)
            dz[f - 1] = SEAT_Z + 0.0015 - co[on, 2].min()
        idx = np.arange(a4, b4 + 1, 3) - 1
        d = np.interp(np.arange(a4 - 1, b4), idx, dz[idx])
        H[a4 - 1:b4, 2] += d
        write(M)
    # legs: stretched forward, heels on the floor (planted, no slide)
    P, r, fw = body_axes(T, M, H)
    for side in ('Left', 'Right'):
        ia = T.map[side + 'Foot']
        tgt = P[:, ia].copy()
        mid = (a4 + b4) // 2 - 1
        base = P[mid, ia] + fw[mid] * 0.20
        tgt[a4 - 1:b4, 0] = base[0]; tgt[a4 - 1:b4, 1] = base[1]; tgt[a4 - 1:b4, 2] = 0.0975
        w = ins(4)
        Mn = leg_ik(T, M, H, side, tgt, P)
        M[w > 0] = Mn[w > 0]
    write(M)
    # feet: lowest shoe point on the floor (0-2 mm) for the seated frames
    foot = np.isin(lab, ['foot.L', 'foot.R', 'toe.L', 'toe.R', 'heel.02.L', 'heel.02.R'])
    sc.frame_set((a4 + b4) // 2); fz = eval_co(body)[foot][:, 2].min()
    print('SEAT: feet min z', round(fz, 4))

    # ---------------- feet on the floor in every standing / walking shot (lowest shoe point 0.5 mm above z=0)
    write(M)
    fz = np.zeros(NF)
    for f in range(1, NF + 1):
        sh_ = next(k for k in range(1, 11) if frames(k)[0] <= f <= frames(k)[1])
        if sh_ in (4, 10): continue
        sc.frame_set(f); fz[f - 1] = eval_co(body)[foot][:, 2].min()
    for i in (1, 2, 3, 5, 6, 7, 8, 9):
        a_, b_ = frames(i)
        cz = sm(fz[a_ - 1:b_] - 0.0005, 1.5 if i == 9 else 2.5)
        lift = max(0.0, float(np.max(cz - (fz[a_ - 1:b_] - 0.0005))))
        H[a_ - 1:b_, 2] -= cz - lift
    write(M)

    # ---------------- posture: level shoulders, head upright (<= 6 deg roll)
    M, tilt0, roll0 = level_posture(T, M, H)
    # ---------------- free arms never inside the body: smallest outward lift per shot that clears the mesh
    import pen_test
    SIDE = arm_masks(lab)
    domw = np.array([max((g.weight for g in v.groups), default=0) / max(sum(g.weight for g in v.groups), 1e-9) for v in body.data.vertices])
    pure = domw >= 0.97
    poly_side = [SIDE[p.vertices[0]] for p in body.data.polygons]
    FREE = {4: ('Left', 'Right'), 9: ('Left', 'Right')}
    ang = {(s_, sd): 0.0 for s_, sds in FREE.items() for sd in sds}
    Mbase = M.copy()
    def arm_depth(s_, sd, Mx):
        a_, b_ = frames(s_); worst = 0.0
        sidx0 = np.nonzero((SIDE == sd[0]) & pure)[0][::2]
        for f in range(a_, b_ + 1, 4):
            sc.frame_set(f); co, pl = pen_test.eval_obj(body)
            el = np.array(G.matrix_world @ G.pose.bones['forearm.' + sd[0]].head)
            sidx = sidx0[np.linalg.norm(co[sidx0] - el, axis=1) > 0.06]
            mask = [ps != sd[0] for ps in poly_side]
            worst = max(worst, pen_test.depth_inside(co[sidx], co, pl, mask))
        return worst
    for it in range(8):
        M = Mbase.copy()
        for (s_, sd), v in ang.items():
            w = ins(s_) * v
            M = abduct(T, M, H, sd, w)
        write(M)
        done = True
        for (s_, sd) in ang:
            d = arm_depth(s_, sd, M)
            if d > 0.0008:
                ang[(s_, sd)] += float(np.clip(d * 1000 * 0.8 + 1.5, 2.0, 12.0)); done = False
        print('ARMS iter', it, {f'{k[0]}{k[1][0]}': round(v, 1) for k, v in ang.items()})
        if done: break
    # hands behind the back: move them further back until no arm vertex is inside the body
    M_ab = M.copy(); back = 0.0
    for it in range(6):
        M = hands_behind_back(T, M_ab.copy(), H, W_BACK, back)
        write(M)
        worst = 0.0
        for s_ in (1, 2, 3, 5, 6, 7, 8):
            for sd in ('Left', 'Right'):
                if W_BACK[sd][frames(s_)[0] - 1] < 0.5: continue
                worst = max(worst, arm_depth(s_, sd, M))
        print('BACK iter', it, 'back', round(back, 3), 'depth mm', round(worst * 1000, 2))
        if worst <= 0.0008: break
        back += min(0.03, worst * 0.9 + 0.004)
    sc.frame_set(1)

    # ---------------- shot 6: curled index finger under the chin (thinking)
    head_rest = T.H[T.map['Head']]
    co0 = np.array([body.matrix_world @ v.co for v in body.data.vertices])   # rest
    jaw = co0[(lab == 'Jaw')]
    low = jaw[jaw[:, 2] < np.percentile(jaw[:, 2], 12)]
    chin = low[np.argmin(low[:, 1])]
    chin_off = T.R[T.map['Head']].T @ (chin - head_rest) if False else (chin - head_rest)
    w6 = ins(6) * 0
    face_lab = np.isin(lab, ['Head', 'Jaw', 'Neck', 'spine.005'])
    hand_lab = np.isin(lab, list(HAND_R))
    t6 = F(9.3)
    def eval6_unused(up_off):
        M6 = finger_on_chin(T, M.copy(), H, w6, chin_off + np.array([0, 0, up_off]))
        write(M6); sc.frame_set(t6); co = eval_co(body)
        g = min_gap(co[hand_lab], co[face_lab]); d = arm_depth(6, 'Right', M6)
        print('CHIN off', round(up_off, 4), 'gap mm', round(g * 1000, 2), 'pen mm', round(d * 1000, 2))
        return g, d, M6
    best = None
    M6 = M
    M = M6

    # ---------------- shot 8: hands on hips (palms resting on the hips)
    w8 = ins(8) * 0
    t8 = F(14.3)
    hip_lab = np.isin(lab, ['Hips', 'pelvis.L', 'pelvis.R', 'thigh.L', 'thigh.R', 'Spine'])
    def eval8(outv):
        M8 = hands_on_hips(T, M.copy(), H, w8, outv)
        write(M8); sc.frame_set(t8); co = eval_co(body)
        g = min_gap(co[hand_lab], co[hip_lab]); d = max(arm_depth(8, 'Left', M8), arm_depth(8, 'Right', M8))
        print('HIPS out', round(outv, 4), 'gap mm', round(g * 1000, 2), 'pen mm', round(d * 1000, 2))
        return g, d, M8
    best = None
    M8 = M
    M = M8

    # ---------------- shot 7: lean toward the canvas while drawing
    M = spine_pitch(T, M, H, ins(7) * 10.0 * win(11.35, 12.80, 0.35, 0.25))
    write(M)
    # ---------------- shot 7: pen from the pocket to the canvas
    tune = json.load(open(os.path.join(HERE, '..', 'data', 'grip_tune.json')))
    REL = Matrix(gd['rel']) @ Matrix.Translation((0, 0, -0.068)) @ Matrix.Translation((0, tune['dy'], 0.09 + tune['dz'])) @ Matrix.Rotation(math.radians(tune['rot']), 4, 'X') @ Matrix.Translation((0, 0, -0.09)); REL_I = REL.inverted()
    pk = bpy.data.objects['PenPocket']
    a7, b7 = frames(7)
    pocketW = {}
    for f in range(a7, b7 + 1):
        sc.frame_set(f); pocketW[f] = pk.matrix_world.copy()
    s_arm = G.matrix_world.to_scale()[0]
    canvas_y = PAINT_C[1] - 0.0003
    import props
    head_y = PAINT_C[2] - props.PH / 2 + props.PH * props.HEAD_Y
    dots = {}
    for k in (1, 2):
        cx = PAINT_C[0] + (props.FIG_X[k] - 0.5) * props.PW
        for sgn, nm in ((-1, 'L'), (1, 'R')):
            dots[(k, nm)] = Vector((cx + sgn * props.PW * 0.026, canvas_y, head_y + props.PW * 0.012))
    zdraw = Vector((0.22, -0.75, 0.50)).normalized()
    palm_draw = Vector((-0.55, 0.45, -0.70))
    def drawW(p, lift=0.0):
        return pen_pose(p + Vector((0, -lift, 0)), zdraw, palm_draw)
    keys = [  # (time, pen world matrix or 'pocket')
        (11.30, None), (11.55, None), (11.95, drawW(dots[(1, 'L')], 0.02)),
        (12.03, drawW(dots[(1, 'L')])), (12.11, drawW(dots[(1, 'L')], 0.002)), (12.19, drawW(dots[(1, 'R')], 0.002)),
        (12.26, drawW(dots[(1, 'R')])), (12.33, drawW(dots[(1, 'R')], 0.006)), (12.48, drawW(dots[(2, 'L')], 0.006)),
        (12.55, drawW(dots[(2, 'L')])), (12.62, drawW(dots[(2, 'L')], 0.002)), (12.69, drawW(dots[(2, 'R')], 0.002)),
        (12.74, drawW(dots[(2, 'R')])), (12.80, drawW(dots[(2, 'R')], 0.02)), (12.91, pen_pose(dots[(2, 'R')] + Vector((0.16, -0.16, -0.22)), zdraw, palm_draw)), (12.95, pen_pose(dots[(2, 'R')] + Vector((0.17, -0.17, -0.24)), zdraw, palm_draw))]
    touch = {(1, 'L'): 12.03, (1, 'R'): 12.26, (2, 'L'): 12.55, (2, 'R'): 12.74}
    fg = F(tg)
    Pfk = target_fk(T, M, H)
    def penW(f):
        t = (f - 1) / FPS
        fwv = Vector(fw[a7 - 1]); rvv = Vector(r[a7 - 1]); ch = Vector(Pfk[a7 - 1, T.map['Spine2']])
        hold = pen_pose(ch + fwv * 0.30 + rvv * 0.20 + Vector((0, 0, -0.07)), zdraw, palm_draw)       # just pulled out, in front of the chest
        hold2 = pen_pose(ch + fwv * 0.31 + rvv * 0.20 + Vector((0, 0, -0.03)), zdraw, palm_draw)      # raises it a little and clicks it
        mid = pen_pose(ch + fwv * 0.33 + rvv * 0.18 + Vector((0, 0, 0.06)), zdraw, palm_draw)
        seq = [(10.45, hold), (11.20, hold2), (11.55, mid)] + [(tt, m) for tt, m in keys if m is not None]
        for (t0, m0), (t1, m1) in zip(seq[:-1], seq[1:]):
            if t <= t1:
                u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u)
                return lerp_m(m0, m1, u)
        return seq[-1][1]
    PW_ = {f: penW(f) for f in range(a7, b7 + 1)}
    # hand target per frame; before the grab: approach the pre-grab pose from the idle hand
    tgt = Pfk[:, T.map['RightHand']].copy(); Rt = M[:, T.map['RightHand']].copy()
    w7 = np.zeros(NF)
    for f in range(a7, b7 + 1):
        t = (f - 1) / FPS
        HB = PW_[f] @ REL_I
        tgt[f - 1] = np.array(HB.translation)
        Rt[f - 1] = np.array(HB.to_3x3().normalized())
        w7[f - 1] = 1.0
    pole7 = norm(-UP[None] * 0.45 + fw * 0.25 + r * 0.85)
    for it in range(2):
        M = arm_ik_pole(T, M, H, 'Right', tgt, pole7, w7)
        M = set_hand(T, M, 'Right', Rt, w7)
    a_s = fg + 2; e_s = F(11.97)
    for j in [T.map['RightArm'], T.map['RightForeArm'], T.map['RightHand']]:
        q = mocap.mat_to_quat(M[a_s - 1:e_s, j]); q = q * np.sign(np.sum(q * q[:1], -1, keepdims=True) + 1e-9)
        qs = sm(q, 2.0); qs /= np.linalg.norm(qs, axis=-1, keepdims=True)
        nq = len(q); w_ = np.minimum(np.clip(np.arange(nq) / 4.0, 0, 1), np.clip((nq - 1 - np.arange(nq)) / 4.0, 0, 1))[:, None]
        qq = q * (1 - w_) + qs * w_; qq /= np.linalg.norm(qq, axis=-1, keepdims=True)
        Rn = mocap.quat_to_mat(qq); D = Rn @ np.swapaxes(M[a_s - 1:e_s, j], -1, -2)
        M[a_s - 1:e_s, j] = Rn
        for k in rig.descendants(T, j):
            if k not in (T.map['RightForeArm'], T.map['RightHand']): M[a_s - 1:e_s, k] = D @ M[a_s - 1:e_s, k]
    write(M)
    # check: the hand matrix really equals the target (pen does not jump at the grab)
    sc.frame_set(fg); HBb = G.matrix_world @ G.pose.bones['hand.R'].matrix
    err = ((HBb @ REL).translation - PW_[fg].translation).length
    print('PEN-in-hand match error mm', round(err * 1000, 2))
    # pen constraints: pocket until the grab, hand after
    pen = bpy.data.objects['Pen']; pen.constraints.clear(); pen.parent = None; pen.matrix_basis = Matrix()
    ph = bpy.data.objects.new('PenHand', None); sc.collection.objects.link(ph)
    ph.parent = G; ph.parent_type = 'BONE'; ph.parent_bone = 'hand.R'
    ph.matrix_parent_inverse = Matrix()
    # child of bone: world = arm @ bone(tail-based) @ basis -> set basis so world = HB @ REL
    sc.frame_set(fg); bpy.context.view_layer.update()
    ph.matrix_world = (G.matrix_world @ G.pose.bones['hand.R'].matrix) @ REL
    cp = pen.constraints.new('CHILD_OF'); cp.name = 'pocket'; cp.target = pk; cp.inverse_matrix = Matrix()
    ch = pen.constraints.new('CHILD_OF'); ch.name = 'hand'; ch.target = ph; ch.inverse_matrix = Matrix()
    for f, a_, b_ in ((1, 1, 0), (fg, 0, 1), (frames(8)[0], 1, 0)):
        cp.influence = a_; ch.influence = b_
        cp.keyframe_insert('influence', frame=f); ch.keyframe_insert('influence', frame=f)
    for fc in pen.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    # ink dots appear when the tip touches
    for (k, nm), t in touch.items():
        d = bpy.data.objects[f'InkDot_{k}_{nm}']
        d.scale = (0, 0, 0); d.keyframe_insert('scale', frame=1)
        d.scale = (1, 1, 1); d.keyframe_insert('scale', frame=F(t))
        for fc in d.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    # fingers: close thumb / index / middle onto the pen in the real pose (one fixed set while held)
    fs = F(12.30); sc.frame_set(fs)
    pm = pen.matrix_world; c_ = np.array(pm.translation); d_ = np.array(pm.to_3x3() @ Vector((0, 0, 1))); d_ /= np.linalg.norm(d_)
    c_ = c_ + d_ * 0.09
    scale = {'Thumb': 1.0, 'Index': 1.0, 'Middle': 1.0}
    base_g = {k2: tuple(v2) for k2, v2 in gd['curls'].items()}
    fc_paths = [fc for fc in G.animation_data.action.fcurves if any(f'pose.bones["{b}' in fc.data_path for b in ('thumb', 'index', 'middle', 'ring', 'pinky'))]
    for fc in fc_paths: fc.mute = True
    scale = dict(tune['scale'])
    grip.pose_fingers(G, {k2: tuple(x * scale.get(k2, 1.0) for x in v2) for k2, v2 in base_g.items()})
    gg = grip._gaps(G, body, c_, d_, -0.09, 0.043)
    print('GRIP in pose', {k2: round(float(v2), 2) for k2, v2 in gg.items()}, {k2: round(v2, 2) for k2, v2 in scale.items()})
    for fc in fc_paths: fc.mute = False
    QR['grip'] = finger_quats(G, {k2: tuple(x * scale.get(k2, 1.0) for x in v2) for k2, v2 in base_g.items()})
    for i_, (f_, sd_, Q_) in enumerate(tl):
        if sd_ == 'R' and f_ >= fg and f_ <= frames(7)[1]: tl[i_] = (f_, sd_, QR['grip'])
    write(M)
    sc.frame_set(F(12.3)); co_ = eval_co(body)
    pmi = pen.matrix_world.inverted()
    hl = np.array([pmi @ Vector(p_) for p_ in co_[np.isin(lab, list(HAND_R))]])
    rr_ = np.hypot(hl[:, 0], hl[:, 1])
    zs = np.arange(0.040, 0.1181, 0.004); prof = []
    for z_ in zs:
        sel = np.abs(hl[:, 2] - z_) < 0.003
        rmin = rr_[sel].min() if sel.any() else 0.02
        prof.append(float(np.clip(rmin - 0.0026, 0.0045, 0.0062)))
    prof = np.minimum(prof, np.convolve(np.pad(prof, 1, mode='edge'), np.ones(3) / 3, 'valid'))
    import props as PR
    sl = [(0.0, zs[0] - 0.004), (0.0045, zs[0] - 0.004)] + [(float(r_), float(z_)) for r_, z_ in zip(prof, zs)] + [(0.0045, zs[-1] + 0.004), (0.0, zs[-1] + 0.004)]
    sleeve = PR.lathe('PenGrip', sl, 32, PR.mat('PenGrip', (0.015, 0.015, 0.02), 0.85))
    sleeve.parent = pen; sleeve.matrix_parent_inverse = Matrix()
    print('GRIP SLEEVE radii mm', [round(x * 1000, 1) for x in prof])
    loc_ = np.array([pmi @ Vector(p_) for p_ in co_[np.isin(lab, list(HAND_R))]])
    near_ = loc_[(np.hypot(loc_[:, 0], loc_[:, 1]) < 0.025) & (loc_[:, 2] > 0.10) & (loc_[:, 2] < 0.14)]
    angs = np.arctan2(near_[:, 1], near_[:, 0]) if len(near_) else np.zeros(0)
    cand = np.linspace(-np.pi, np.pi, 72, endpoint=False)
    score = [np.min(np.abs((angs - c0 + np.pi) % (2 * np.pi) - np.pi)) if len(angs) else 9 for c0 in cand]
    th = cand[int(np.argmax(score))]
    clip = bpy.data.objects['PenClip']; clip.rotation_euler = (0, 0, th - math.pi / 2)
    print('CLIP angle', round(math.degrees(th), 1), 'clearance deg', round(math.degrees(max(score)), 1), 'hand verts near top', len(near_))
    tipcheck = []
    for (k, nm), t in touch.items():
        sc.frame_set(F(t)); tip = pen.matrix_world.translation
        tipcheck.append(round((tip.y - canvas_y) * 1000, 2))
    print('PEN tip vs canvas at touches (mm, + = behind canvas surface)', tipcheck)

    # ---------------- final guard action + fingers
    write(M)
    np.savez(os.path.join(HERE, '..', 'build', 'guard_final.npz'), M=M, H=H)
    # constant across cuts: set interpolation of finger keys at shot starts to keep the hold
    print('ANIM guard done')
    return T, M, H, fw, r


def manager_and_visitors():
    sc = bpy.context.scene
    Mg = bpy.data.objects['Manager']
    a9, b9 = frames(9); n9 = b9 - a9 + 1
    # pointing direction of the clip at heading 0
    seq = mocap.Sequence(fps=FPS); seq.add('point', start=1.70, end=1.70 + (n9 + 4) / FPS)
    res = mocap.apply(Mg, seq, start_frame=a9, at=(0, 0), heading=0)
    Pp = target_fk(res.T, res.M, res.hips); k = min(25, len(Pp) - 1)
    v = Pp[k, res.T.map['RightHand']] - Pp[k, res.T.map['RightArm']]
    ang_pt = math.degrees(math.atan2(v[0], -v[1]))
    spot = np.array([15.20, 1.30])
    bpy.data.objects['Manager_root'].location = (spot[0], spot[1], 0); bpy.context.view_layer.update()
    door_dir = DOOR - spot; ang_door = math.degrees(math.atan2(door_dir[0], -door_dir[1]))
    hd = ang_door - ang_pt
    res = mocap.apply(Mg, seq, start_frame=a9, at=tuple(spot), heading=hd)
    M = res.M.copy()
    M = rig.set_fingers(res.T, M, 'Right', {'Index': (0, 0, 0), 'Middle': (80, 95, 60), 'Ring': (85, 95, 60), 'Pinky': (85, 95, 60), 'Thumb': (25, 30, 20)}, np.ones(len(M)))
    mocap.write_action(res.T, M, res.hips, a9, 'manager')
    print('MANAGER heading', round(hd, 1), 'point angle', round(ang_pt, 1))
    for nm, spot_, hd_ in (('Visitor1', (9.95, 2.65), -137), ('Visitor2', (8.55, 0.50), -90)):
        V = bpy.data.objects[nm]
        bpy.data.objects[nm + '_root'].location = (spot_[0], spot_[1], 0); bpy.context.view_layer.update()
        seq = mocap.Sequence(fps=FPS); seq.add('idle_still', start=1.0 if nm == 'Visitor1' else 4.0, end=(4.0 if nm == 'Visitor1' else 7.0))
        mocap.apply(V, seq, start_frame=1, at=spot_, heading=hd_)
    for nm in ('Manager', 'Visitor1', 'Visitor2'):
        root = bpy.data.objects[nm + '_root']
        ms = [c for c in root.children_recursive if c.type == 'MESH']
        rng_ = range(frames(9)[0], frames(9)[1] + 1) if nm == 'Manager' else range(1, frames(1)[1] + 1)
        z0 = root.location.z; zs = []
        for f in rng_:
            sc.frame_set(f); zs.append(min(eval_co(m)[:, 2].min() for m in ms))
        zs = sm(np.array(zs), 1.0)
        for f, z in zip(rng_, zs):
            root.location.z = z0 - z + 0.0005; root.keyframe_insert('location', index=2, frame=f)
    # visibility
    def vis(root_name, shown):
        root = bpy.data.objects[root_name]
        objs = [root] + list(root.children_recursive)
        for o in objs:
            if o.type not in ('MESH',): continue
            for f in range(1, NF + 1):
                h = not shown(f)
                if f == 1 or h != (not shown(f - 1)):
                    o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
    vis('Manager_root', lambda f: frames(9)[0] <= f <= frames(9)[1])
    vis('Visitor1_root', lambda f: f <= frames(1)[1])
    vis('Visitor2_root', lambda f: f <= frames(1)[1])
    gv = lambda f: f < frames(10)[0]
    G = bpy.data.objects['Guard']
    for o in [c for c in G.children_recursive if c.type == 'MESH']:
        for f in (1, frames(10)[0]):
            o.hide_render = not gv(f); o.keyframe_insert('hide_render', frame=f)
    for o in [bpy.data.objects['Pen']] + list(bpy.data.objects['Pen'].children):
        for f, h in ((1, False), (frames(8)[0], True)):
            o.hide_render = h; o.hide_viewport = h; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)


def faces_and_props():
    G = bpy.data.objects['Guard']
    K = fool_face.key_expr
    # blinks: every ~3 s while the eyes are open (4 frames)
    def blink(t):
        f = F(t); K(G, 'neutral', f - 2); K(G, 'blink', f); K(G, 'neutral', f + 2)
    K(G, 'neutral', 1); blink(1.35)
    K(G, 'neutral', F(2.30)); K(G, 'proud', F(2.62)); K(G, 'proud', frames(2)[1])
    K(G, 'bored', frames(4)[0]); K(G, 'bored', F(4.80)); K(G, 'yawn', F(5.12)); K(G, 'yawn', F(5.45)); K(G, 'bored', F(5.80)); K(G, 'bored', frames(4)[1])
    K(G, 'neutral', frames(5)[0]); blink(6.9); K(G, 'neutral', frames(5)[1])
    K(G, 'neutral', frames(6)[0]); K(G, 'think', F(8.85)); K(G, 'think', F(9.70)); K(G, 'proud', F(10.05)); K(G, 'proud', frames(6)[1])
    K(G, 'neutral', frames(7)[0]); blink(11.6); K(G, 'neutral', frames(7)[1])
    K(G, 'proud', frames(8)[0]); K(G, 'grin', F(13.45)); K(G, 'grin', frames(8)[1])
    K(G, 'sad', frames(9)[0]); K(G, 'sad', frames(9)[1])
    # glow on the blank faces at "no face" (7.80-8.12)
    mx = bpy.data.materials['GlowRing'].node_tree.nodes['Mix Shader']
    for t, v in ((1, 0), (F(7.72), 0), (F(7.86), 1), (F(8.25), 1), (F(8.38), 0)):
        mx.inputs[0].default_value = v; mx.inputs[0].keyframe_insert('default_value', frame=t)
    # clock: 10:08, minute creeps, second hand ticks once a second
    hands = {n: bpy.data.objects['Clock' + n] for n in ('Hour', 'Minute', 'Second')}
    hands['Hour'].rotation_euler = (0, 0, -math.radians(30 * (10 + 8 / 60)))
    for f in range(1, NF + 1, 1):
        t = (f - 1) / FPS
        hands['Minute'].rotation_euler = (0, 0, -math.radians(48 + 1.2 * t)); hands['Minute'].keyframe_insert('rotation_euler', frame=f)
        hands['Second'].rotation_euler = (0, 0, -math.radians(6 * (15 + math.floor(t)))); hands['Second'].keyframe_insert('rotation_euler', frame=f)


def cameras(T, M, H, fw, r):
    sc = bpy.context.scene
    cam = bpy.data.objects.get('Cam') or bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.sensor_width = 36
    P = target_fk(T, M, H)
    head = P[:, T.map['Head']] + np.array([0, 0, 0.07])
    chest = P[:, T.map['Spine2']]
    hips = P[:, T.map['Hips']]
    def S(x, s=3):
        out_ = x.copy()
        for i_ in range(1, 11):
            a_, b_ = frames(i_); out_[a_ - 1:b_] = sm(x[a_ - 1:b_], s)
        return out_
    headS, chestS, hipsS = S(head), S(chest), S(hips)
    out = [None] * NF
    V = lambda a: Vector(tuple(a))
    pen = bpy.data.objects['Pen']
    head_z = PAINT_C[2] - 0.7 + 1.4 * 0.79
    faces_all = Vector((PAINT_C[0], PAINT_C[1], head_z))
    faces_mid = Vector((PAINT_C[0] + 0.17, PAINT_C[1], head_z))
    for f in range(1, NF + 1):
        t = (f - 1) / FPS; i = next(k for k in range(1, 11) if frames(k)[0] <= f <= frames(k)[1])
        fv, rv = V(fw[f - 1]), V(r[f - 1]); up = Vector((0, 0, 1))
        if i == 1:      # close on the face under the cap -> pull back up and out: the gallery, visitors far behind
            u = mv(t, 0.0, 1.1); c = V(headS[f - 1])
            loc = c + fv * (0.55 + 2.6 * u + 0.25 * t / 2) + rv * (0.10 + 0.35 * u) + up * (0.02 + 0.75 * u)
            tgt = c - up * (0.0 + 0.62 * u) - rv * 0.45 * u; lens = 32 - 7 * u
        elif i == 2:    # push in from the chest to the badge + radio (uniform)
            u = mv(t, 2.05, 2.7); c = V(chestS[f - 1]) - up * 0.10
            loc = c + fv * (1.25 - 0.62 * u - 0.12 * (t - 2.05) / 1.65) + rv * (0.18 - 0.05 * u) + up * 0.05
            tgt = c - up * 0.03 * u; lens = 35
        elif i == 3:    # the clock, slow creep in
            ck = bpy.data.objects['Clock'].matrix_world; cpos = ck.translation; nrm = (ck.to_3x3() @ Vector((0, 0, 1))).normalized()
            u = (t - 3.70) / 0.8
            loc = cpos + nrm * (0.95 - 0.2 * u) + Vector((0, 0, -0.08)); tgt = cpos; lens = 45
        elif i == 4:    # wide lens close on him slumped on the bench; slow creep in
            c = V(headS[f - 1]); u = (t - 4.50) / 1.45
            loc = c + fv * (0.95 - 0.25 * u) + rv * 0.12 - up * 0.10; tgt = c - up * 0.12; lens = 26
        elif i == 5:    # over his shoulder, push toward the painting, land on the three blank faces
            u = mv(t, 6.0, 7.0); c = V(headS[frames(5)[0] - 1])
            a = c - fv * 0.45 + rv * 0.36 + up * 0.06
            b = faces_all + Vector((0, -1.45, -0.02))
            loc = a.lerp(b, u) + rv * 0.25 * math.sin(math.pi * u) + Vector((0, 0.10 * max(0, t - 7.0) / 1.4, 0))
            tgt = (V(PAINT_C) + Vector((0, 0, 0.25))).lerp(faces_all + Vector((0, 0, -0.12)), u); lens = 30 - 2 * u
        elif i == 6:    # low wide lens close on his face, slow 20 deg orbit
            c = V(headS[f - 1]); u = (t - 8.40) / 2.05; ang = math.radians(-10 + 20 * u)
            d = fv * math.cos(ang) + rv * math.sin(ang)
            loc = c + d * 0.62 - up * 0.20; tgt = c - up * 0.06; lens = 26
        elif i == 7:    # macro: pocket -> follow the pen -> the two faces getting eyes
            pk = bpy.data.objects['PenPocket']
            sc.frame_set(f); tip = pen.matrix_world.translation.copy()
            pk7 = bpy.data.objects['PenPocket']
            if not hasattr(cameras, 'pk0'):
                sc.frame_set(F(10.50)); cameras.pk0 = pen.matrix_world.translation.copy() + Vector((0, 0, 0.05))
                cameras.fv0 = fv.copy(); cameras.rv0 = rv.copy()
            p0 = cameras.pk0; fv0, rv0 = cameras.fv0, cameras.rv0
            sh0 = V(chestS[frames(7)[0] - 1]) + up * 0.22
            cam1 = sh0 + rv0 * 0.58 + fv0 * 0.18 - up * 0.18 - rv0 * 0.04 * (t - 10.45)
            sc.frame_set(f); tip = pen.matrix_world.translation.copy()
            c1 = faces_mid
            cam2 = c1 + Vector((0.42, -0.42, 0.02)) + Vector((0.0, -0.03 * max(0, t - 12.0), 0))
            u = mv(t, 11.40, 12.0)
            loc = cam1.lerp(cam2, u)
            tgt = (p0.lerp(tip, min(1, max(0, (t - 10.98) / 0.4)) * 0.5)).lerp(c1, u); lens = 30 + 2 * u
        elif i == 8:    # pull back from the ruined painting to him, hands on hips; slow orbit the other way
            u = mv(t, 12.95, 13.9)
            a = faces_mid + Vector((0.05, -0.62, -0.02))
            b = Vector((12.02, 1.05, 1.52))
            loc = a.lerp(b, u) + Vector((-0.10 * (t - 12.95) / 2.55, -0.08 * (t - 12.95) / 2.55, 0))
            tgt = faces_mid.lerp(Vector((11.92, 3.6, 1.28)), u); lens = 32 - 7 * u
        elif i == 9:    # side tracking with him walking out, the manager pointing at the door
            c = V(hipsS[f - 1]); mgr = Vector((15.20, 1.30, 0.95)); mid = c.lerp(mgr, 0.45)
            c0 = V(hipsS[frames(9)[0] - 1]).lerp(mgr, 0.45)
            loc = c0 + Vector((0.45 * (t - 15.5) / 1.35, -3.0, 0.55)); tgt = mid + Vector((0, 0, 0.25)); lens = 22
        else:           # crane up over the empty gallery, the painting with its new eyes in the middle
            u = mv(t, 16.85, 19.7) * 0.75 + 0.25 * (t - 16.85) / 2.85
            loc = Vector((12.37, -0.9 - 1.1 * u, 1.55 + 0.85 * u)); tgt = V(PAINT_C) + Vector((0, 0, 0.0 - 0.55 * u)); lens = 22
        out[f - 1] = (tuple(loc), tuple(tgt), lens)
    cam_keys(cam, out)


def run():
    T, M, H, fw, r = main()
    manager_and_visitors()
    faces_and_props()
    cameras(T, M, H, fw, r)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
    print('SAVED museum_anim.blend')


if __name__ == '__main__':
    run()
