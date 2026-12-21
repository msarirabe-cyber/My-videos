"""Bokito video - SEGMENT A (video 0.0-14.3 s, beats 1-2), set zoo_berlin.
Baby Bokito in the straw with his mother -> pull back to the Berlin Zoo gorilla house -> back to the baby ("Bokito") ->
the camera wraps round the baby to look past him through the glass: Yvonne standing at it, staring ("Yvonne") ->
slow push along her gaze, through the baby's eyes, to her face -> "fell in love": hearts pop into her eyes + she smiles.
End state at 14.3 s: tight on her face (eyes + hearts), camera inside the enclosure looking out through the glass.

usage (bpy venv):  python seg_A.py -- stills            key-moment stills -> stills/ + wip/segA_*.jpg
                   python seg_A.py -- proto PCT SAMPLES t1 t2 ...   quick low-res frames at those seconds -> wip/segA_proto_*
                   python seg_A.py -- frames F0 F1 OUTDIR [PCT]    final frames (skip existing)
                   python seg_A.py -- scan                checks on every frame of the segment (table)
Video frame = 1 + round(t * 30)."""
import bpy, sys, os, math, time, json, shutil
import numpy as np
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); SCR = os.path.dirname(HERE); REPO = '/home/user/My-videos/'
sys.path[:0] = [SCR, SCR + '/sets', REPO + 'mocap', REPO + 'bokito_video/facecap']
import bk_cast as C, bk_cam, bk_gorilla, mocap
import zoo_berlin as Z, zoo_kit as K, effects as FX
import apply_face

PF = '/mnt/project-files/bokito_video/'
STILLS, WIP = PF + 'stills/', PF + 'wip/'
FPS = 30
def fr(t): return 1 + int(round(t * FPS))
T_END = 14.7; F0, F1 = 1, 441                     # TAKES.md: segment A renders frames 1-441 (B starts at 442)
T_THANK = float(os.environ.get('T_THANK', 11.85))   # her hands come up to her chest (mx_thankful starts)
T_LOVE = 12.35                                    # "fell in love": hearts pop + smile

# staging (world = set local, origin 0)
NEWBORN_SCALE = float(os.environ.get('NEWBORN_SCALE', 0.22))
NB_CLIP = os.environ.get('NB_CLIP', 'ape_hunch')
WITH_MOTHER = os.environ.get('MOTHER', '0') == '1'
NB_REGULAR = os.environ.get('NB_REGULAR', '1') == '1'   # Solo, round 6b: regular gorilla model, just smaller   # Solo, round 6: A1/A2 show only the baby
NB_AT = (float(os.environ.get('NB_X', 0.05)), float(os.environ.get('NB_Y', 1.75)))   # the newborn's nest spot
NB_HEADING = 8.0
NB_PITCH = float(os.environ.get('NB_PITCH', -45.0))   # leans back: a newborn sitting on his bottom, not standing
VIS_THINK = float(os.environ.get('VIS_THINK', 7.2))   # the visitor starts mx_thinking (4.3 s)
CUP_FWD = float(os.environ.get('CUP_FWD', 0.09))
MOM_CLIP = os.environ.get('MOM_CLIP', 'ape_hunch')
NB_FWD, NB_DOWN = float(os.environ.get('NB_FWD', 0.07)), float(os.environ.get('NB_DROP', 0.16))   # gap between his back and her chest / his hips below her Spine2
CUP_W = float(os.environ.get('CUP_W', 0.345))          # m from his centre to each of her hands
BIG_AT, BIG_HEAD = (0.42, 0.85), -16.0            # four months on: playing by the glass, turned a little to Yvonne
T_WALK, WALK_SEC = 6.85, 1.6                      # Yvonne walks up to the glass (already walking at A3's first frame), stops on 'Yvonne' 8.7
WALK_SPEED = float(os.environ.get('WALK_SPEED', 0.85))
BABY_SCALE = float(os.environ.get('BABY_SCALE', 0.30))
MOM_AT, MOM_HEAD = (-0.05, 2.95), 8.0            # crouched in the nest facing the glass
MOM_SCALE = 0.86
YV_HEAD = 180.0
YV_PITCH = float(os.environ.get('YV_PITCH', 22.0))   # deg her head looks down at the baby (her eyes do the rest)
HEART_GAP = float(os.environ.get('HEART_GAP', 0.010))
REACH_OUT = float(os.environ.get('REACH_OUT', 0.06))  # m the rising hand is carried out in front of her belly
HEART_K = float(os.environ.get('HEART_K', 2.0))       # heart width = 2x the iris: reads as hearts on a phone   # m in front of the cornea: clears the lids when she smiles
VIS_AT = (1.0, -2.62)
JAW_SHUT = float(os.environ.get('JAW_SHUT', -15.0))     # deg: the model's rest lips are parted                                   # faces into the enclosure (+Y)


def log(*a): print('SEGA', *a, flush=True)


def ray_down(objs, x, y, z0=1.5):
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in objs:
        if o.type != 'MESH': continue
        mw = o.matrix_world; mi = mw.inverted()
        oe = o.evaluated_get(dg)
        ok, loc, nrm, idx = oe.ray_cast(mi @ Vector((x, y, z0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if ok:
            z = (mw @ loc).z
            if best is None or z > best: best = z
    return best if best is not None else 0.0


def smooth_json(src, dst, sigma=1.2):
    """apply_face's own smoothing needs scipy (not installed here): pre-smooth the capture with numpy instead"""
    d = json.load(open(src)); F = d['frames']
    keys = sorted({k for f in F if f['ok'] for k in f['bs']})
    W = np.array([[f['bs'].get(k, 0.0) if f['ok'] else np.nan for k in keys] for f in F], float)
    for j in range(W.shape[1]):
        col = W[:, j]; g = ~np.isnan(col)
        W[:, j] = np.interp(np.arange(len(col)), np.flatnonzero(g), col[g]) if g.any() else 0.0
    W = mocap.smooth(W, sigma)
    for i, f in enumerate(F):
        f['ok'] = True; f['bs'] = {k: float(W[i, j]) for j, k in enumerate(keys)}
    json.dump(d, open(dst, 'w')); return dst


def head_bone(arm):
    return next(b for b in arm.pose.bones if b.name.split(':')[-1] in ('Head', 'CC_Base_Head'))


def aim_head(arm, target, f0, f1, weight=0.85, max_pitch=22.0, sigma=4.0):
    """small head turn (allowed by hand): the head looks at `target` (world point), no roll; mocap's own small head
    life is kept at (1 - weight). The result is smoothed over time (no shake) and keyed on every frame f0..f1."""
    sc = bpy.context.scene; hb = head_bone(arm)
    Rw = arm.matrix_world.to_3x3().normalized()
    Rr = Rw @ hb.bone.matrix_local.to_3x3().normalized()
    Q = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        hp = arm.matrix_world @ hb.head; eye = hp + Vector((0, 0, 0.09))
        d = Vector(target) - eye
        yaw = math.atan2(d.x, -d.y); pitch = min(math.radians(max_pitch), math.atan2(-d.z, math.hypot(d.x, d.y)))
        W = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X') @ Rr
        Rp = Rw @ hb.matrix.to_3x3().normalized()
        q = Rp.to_quaternion().slerp(W.to_quaternion(), weight)
        Q.append(np.array(q))
    Q = np.array(Q)
    for i in range(1, len(Q)):
        if np.dot(Q[i], Q[i - 1]) < 0: Q[i] = -Q[i]
    Q = mocap.smooth(Q, sigma); Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        m = (Rw.inverted() @ Quaternion(Q[k]).to_matrix()).to_4x4(); m.translation = hb.matrix.translation
        hb.matrix = m
        bpy.context.view_layer.update()
        hb.keyframe_insert('rotation_quaternion', frame=f)


def build_cam(keys, f0, f1, sigma=7.0):
    """bk_cam path, sampled per frame and smoothed so no move starts or stops with a jolt (velocity stays continuous);
    then keyed exactly (bk_cam.build with one key per frame)"""
    T = [(f - 1) / FPS for f in range(f0, f1 + 1)]
    S = [bk_cam.sample(keys, t) for t in T]
    L = np.array([tuple(a[0]) for a in S]); G = np.array([tuple(a[1]) for a in S]); N = np.array([a[2] for a in S])
    pad = int(3 * sigma)
    def sm(x):
        x2 = np.concatenate([x[:1].repeat(pad, 0), x, x[-1:].repeat(pad, 0)]) if x.ndim > 1 else np.concatenate([[x[0]] * pad, x, [x[-1]] * pad])
        # extrapolate the ends linearly so the first/last frames keep moving
        if x.ndim > 1:
            v0, v1 = x[1] - x[0], x[-1] - x[-2]
            x2[:pad] = x[0] - v0 * np.arange(pad, 0, -1)[:, None]; x2[-pad:] = x[-1] + v1 * np.arange(1, pad + 1)[:, None]
        return mocap.smooth(x2, sigma)[pad:-pad]
    L, G, N = sm(L), sm(G), sm(N)
    k2 = [((f - 1) / FPS, tuple(L[i]), tuple(G[i]), float(N[i]), 'lin') for i, f in enumerate(range(f0, f1 + 1))]
    return bk_cam.build(k2, FPS, f0, f1, name='CamA')


def _rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9: return np.eye(3)
    K_ = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K_ + K_ @ K_ * (1 / (1 + c))


def _frame(f, n):
    """3x3 with columns (f, n, f x n), f and n made orthonormal"""
    f = f / np.linalg.norm(f); n = n - f * np.dot(n, f); n /= np.linalg.norm(n)
    return np.stack([f, n, np.cross(f, n)], 1)


def _axis_rot(k, ang):
    k = k / (np.linalg.norm(k) + 1e-12); K_ = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(ang) * K_ + (1 - math.cos(ang)) * K_ @ K_


def hand_on_heart(c, res, side='Right', t_in=(12.0, 12.55), curl_deg=6.0, palm_off=0.026, elbow_fwd=0.30, M_in=None):
    """Coordinator/Solo: the hand goes OPEN and FLAT on her left upper chest, over the heart. mx_thankful brings the
    hand up (its path is kept for the first part); then the palm is laid on the jacket: wrist by two-bone IK (elbow
    down by her ribs), hand turned palm-in with the fingers pointing up and across, fingers open with a relaxed curl.
    The spot on the chest is found on the mesh (ray onto the jacket) and rides on her upper chest bone."""
    from mathutils.bvhtree import BVHTree
    arm = c['arm']; T, hips = res.T, res.hips; M = res.M if M_in is None else M_in
    P = mocap.target_fk(T, M, hips); n = len(M); f0 = res.frames[0]
    i2 = T.map['Spine2']; ih = T.map[side + 'Hand']; ia, ie = T.map[side + 'Arm'], T.map[side + 'ForeArm']
    D2 = np.einsum('fij,jk->fik', M[:, i2], T.R[i2].T)            # upper-chest rotation from rest, per frame
    # 1) the heart spot on the jacket, measured once (arms still down) and carried by the chest bone
    fm = fr(11.4) - f0
    bpy.context.scene.frame_set(fm + f0)
    body = next(o for o in c['ms'] if o.type == 'MESH'); dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(body, dg); mw = body.matrix_world; mi = mw.inverted()
    fwd = D2[fm] @ np.array([0, -1.0, 0]); left = D2[fm] @ np.array([1.0, 0, 0]); up = D2[fm] @ np.array([0, 0, 1.0])
    sh_z = 0.5 * (P[fm, T.map['LeftArm'], 2] + P[fm, T.map['RightArm'], 2])
    base = P[fm, i2].copy(); base[2] = sh_z - 0.16
    aim = base + left * 0.075
    o_ = Vector(aim + fwd * 0.4); d_ = Vector(-fwd)
    hit = bvh.ray_cast(mi @ o_, (mi.to_3x3() @ d_).normalized())
    if hit[0] is None: log('hand_on_heart: no chest hit'); return
    C0 = np.array(mw @ hit[0]); N0 = np.array((mw.to_3x3().inverted().transposed() @ hit[1]).normalized())
    if np.dot(N0, fwd) < 0: N0 = -N0
    log('hand_on_heart: chest spot', np.round(C0, 3), 'normal', np.round(N0, 2))
    rel = D2[fm].T @ (C0 - P[fm, i2]); reln = D2[fm].T @ N0
    # 2) rest hand geometry: finger direction, palm normal (palm side), palm centre
    def H(nm): return np.array(T.head(nm))
    wr0 = H(side + 'Hand'); kn = np.mean([H(side + 'Hand' + k + '1') for k in ('Index', 'Middle', 'Ring', 'Pinky')], 0)
    f_rest = kn - wr0; a_rest = H(side + 'HandIndex1') - H(side + 'HandPinky1')
    n_rest = -np.cross(f_rest, a_rest) if side == 'Right' else np.cross(f_rest, a_rest)      # palm side
    n_rest /= np.linalg.norm(n_rest); pc_rest = 0.55 * (kn - wr0)
    F_rest = _frame(f_rest, n_rest)
    fingers = [i for nm, i in T.map.items() if nm.startswith(side + 'Hand') and nm != side + 'Hand']
    Mo = M.copy(); tgt = P[:, ih].copy(); w_all = np.zeros(n)
    for k in range(n):
        t = (k + f0 - 1) / FPS; w = _sstep(t_in[0], t_in[1], t); w_all[k] = w
        if w <= 0: continue
        C = P[k, i2] + D2[k] @ rel; Nc = D2[k] @ reln; Nc /= np.linalg.norm(Nc)
        upk = D2[k] @ np.array([0, 0, 1.0]); lk = D2[k] @ np.array([1.0, 0, 0])
        f_des = 0.75 * upk + 0.66 * (lk if side == 'Right' else -lk); f_des -= Nc * np.dot(f_des, Nc)
        Dh = _frame(f_des, -Nc) @ F_rest.T                      # rest hand -> on the chest, palm in
        Mh = Dh @ T.R[ih]
        palm = C + Nc * palm_off                                   # palm skin rests on the jacket (palm half-thickness)
        wr_t = palm - Dh @ pc_rest
        tgt[k] = P[k, ih] * (1 - w) + wr_t * w
        Mo[k, ih] = mocap.slerp_mats(M[k:k + 1, ih], Mh[None], np.array([w]))[0]
        kc = np.cross(Dh @ f_rest, -Nc)                         # curl axis: fingers bend toward the palm side
        for i in fingers:
            nm = [a for a, b in T.map.items() if b == i][0]; j = int(nm[-1]) if nm[-1].isdigit() else 1
            ang = math.radians(curl_deg) * j if 'Thumb' not in nm else -math.radians(4.0) * j   # thumb lies flat, a touch away from the palm
            Mf = _axis_rot(kc, ang) @ Dh @ T.R[i]
            Mo[k, i] = mocap.slerp_mats(M[k:k + 1, i], Mf[None], np.array([w]))[0]
    # wrist by IK with the elbow down by her side
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    outv = sh - P[:, i2]; outv[:, 2] = 0; outv /= np.linalg.norm(outv, axis=1, keepdims=True) + 1e-9
    fwdv = np.einsum('fij,j->fi', D2, np.array([0, -1.0, 0]))
    pole = sh - np.array([0, 0, 1.0]) * 0.30 + outv * 0.12 + fwdv * elbow_fwd   # elbow in front of her ribs: the forearm lies ON her front, not in it
    # on the way up the clip's hand skims her belly: carry it a few cm out in front of her while it rises
    tt = (np.arange(n) + f0 - 1) / FPS
    bump = np.array([_sstep(T_THANK, T_THANK + 0.25, t) * (1 - _sstep(t_in[0] + 0.15, t_in[1], t)) for t in tt])
    tgt = tgt + fwdv * (REACH_OUT * bump)[:, None]
    w_all = np.maximum(w_all, (bump > 0.001).astype(float) * 1e-3)
    new_el, new_wr = mocap.two_bone_ik(sh, el, wr, tgt, pole)
    R1 = mocap.swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh); wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = mocap.swing(wr1 - el1, new_wr - el1)
    on = w_all > 0
    Mo[on, ia] = (R1 @ M[:, ia])[on]; Mo[on, ie] = (R2 @ R1 @ M[:, ie])[on]
    # undo the clip's own arm motion where w is 0 (nothing changes before the reach)
    res.M = Mo
    mocap.write_action(T, Mo, hips, f0, res.action.name if res.action else 'mocap')
    res.action = arm.animation_data.action
    P2 = mocap.target_fk(T, Mo, hips)
    err = np.linalg.norm(P2[on, ih] - tgt[on], axis=1)
    log('hand_on_heart: frames %d, wrist error max %.1f mm' % (int(on.sum()), err.max() * 1000))


def arm_depth(c, res, frames, side='Right'):
    """deepest forearm/hand/finger vertex inside her front (m) over the frames: a ray from each arm vertex straight
    out of her front that leaves through her torso surface = that vertex is inside her"""
    from mathutils.bvhtree import BVHTree
    body = next(o for o in c['ms'] if o.type == 'MESH'); gi = {vg.index: vg.name for vg in body.vertex_groups}
    def part(v, names): return sum(e.weight for e in v.groups if gi.get(e.group, '') in names)
    if not hasattr(arm_depth, 'cache'):
        A = [v.index for v in body.data.vertices if part(v, {side + 'ForeArm'} | {n for n in gi.values() if n.startswith(side + 'Hand')}) > 0.6]
        Tv = set(v.index for v in body.data.vertices if part(v, {'Spine', 'Spine1', 'Spine2', 'Hips'}) > 0.5)
        arm_depth.cache = (A, Tv)
    A, Tv = arm_depth.cache
    T = res.T; i2 = T.map['Spine2']; out = {}
    for f in frames:
        bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        oe = body.evaluated_get(dg); me = oe.to_mesh(); mw = body.matrix_world
        V = [mw @ v.co for v in me.vertices]
        polys = [list(p.vertices) for p in me.polygons if all(i in Tv for i in p.vertices)]
        bvh = BVHTree.FromPolygons(V, polys); oe.to_mesh_clear()
        k = f - res.frames[0]; fwd = Vector((res.M[k, i2] @ T.R[i2].T) @ np.array([0, -1.0, 0]))
        worst = 0.0
        for i in A:
            loc, nrm, idx, d = bvh.ray_cast(V[i] + fwd * 0.0005, fwd, 0.4)
            if loc is not None and nrm.dot(fwd) > 0.2: worst = max(worst, d)
        out[f] = worst
    return out


def palm_gap(c, res, frames, side='Right'):
    """closest distance (mm) from the hand/finger skin to the rest of her body (jacket), median over frames"""
    from mathutils.bvhtree import BVHTree
    body = next(o for o in c['ms'] if o.type == 'MESH'); gi = {vg.index: vg.name for vg in body.vertex_groups}
    def w(v, pre): return sum(e.weight for e in v.groups if gi.get(e.group, '').startswith(pre))
    H = [v.index for v in body.data.vertices if w(v, side + 'Hand') > 0.6]
    Tv = set(v.index for v in body.data.vertices if sum(e.weight for e in v.groups if gi.get(e.group, '') in ('Spine1', 'Spine2', 'Spine')) > 0.5)
    out = []
    for f in frames:
        bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        oe = body.evaluated_get(dg); me = oe.to_mesh(); mw = body.matrix_world; V = [mw @ v.co for v in me.vertices]
        bvh = BVHTree.FromPolygons(V, [list(p.vertices) for p in me.polygons if all(i in Tv for i in p.vertices)]); oe.to_mesh_clear()
        out.append(min(bvh.find_nearest(V[i])[3] for i in H))
    return float(np.median(out)) * 1000


def settle_hand(c, res):
    """lay the hand on her heart, then lift palm and forearm off the jacket until no vertex is inside her (<= 2 mm)"""
    M0 = res.M.copy(); po, ef = 0.024, 0.30
    frames = list(range(fr(12.1), F1 + 1, 2))      # the rise and the rest on her chest (before 12.1 s the ray test misreads a hand hanging beside the hips)
    for it in range(int(os.environ.get('SETTLE_IT', 10))):
        hand_on_heart(c, res, palm_off=po, elbow_fwd=ef, M_in=M0)
        d = arm_depth(c, res, frames); worst = max(d.values())
        log('settle_hand pass %d: palm %.3f elbow fwd %.2f -> deepest %.1f mm' % (it, po, ef, worst * 1000))
        if worst <= 0.002: break
        if ef < 0.75: ef += 0.09                        # first bring the elbow forward so the forearm clears her front
        else: po += min(0.01, worst * 0.6 + 0.002)      # then lift the palm a little
    res.depth = worst; res.palm_off = po
    log('settle_hand: palm gap to jacket ~%.0f mm' % palm_gap(c, res, [fr(13.0), fr(14.0)]))


def relax_elbows(arm, res, deg=14.0, weight=None):
    """mx_idle's arms hang almost straight: a relaxed person keeps the elbows a little bent (CLAUDE.md 10.3).
    Forearm + hand + fingers turn forward about the elbow hinge."""
    T, M, hips = res.T, res.M, res.hips
    for side in ('Left', 'Right'):
        ia, ie = T.map[side + 'Arm'], T.map[side + 'ForeArm']
        sub = [i for nm, i in T.map.items() if nm == side + 'ForeArm' or nm.startswith(side + 'Hand')]
        P = mocap.target_fk(T, M, hips)
        best = None
        for sg in (1.0, -1.0):
            M2 = M.copy()
            for k in range(len(M)):
                upd = P[k, ie] - P[k, ia]; fwd = (np.einsum('ij,j->i', M[k, T.map['Hips']] @ T.R[T.map['Hips']].T, np.array([0, -1.0, 0])))
                ax = np.cross(upd, fwd); Rk = _axis_rot(ax * sg, math.radians(deg) * (1.0 if weight is None else float(weight[k])))
                for i in sub: M2[k, i] = Rk @ M[k, i]
            P2 = mocap.target_fk(T, M2, hips)
            gain = np.mean(np.einsum('fi,i->f', P2[:, T.map[side + 'Hand']] - P[:, T.map[side + 'Hand']], np.array([0, 0, 1.0])))
            if best is None or gain > best[0]: best = (gain, M2)
        M = best[1]
    res.M = M
    mocap.write_action(T, M, hips, res.frames[0], res.action.name if res.action else 'mocap')
    res.action = arm.animation_data.action


def pin_feet(arm, res, f_from):
    """the cut from mx_idle into mx_thankful lines the hips up, not the feet: her feet would slide ~15 cm across
    the floor without lifting. Both feet stay exactly where they stood (leg IK, foot rotation kept)."""
    T, M, hips = res.T, res.M, res.hips
    P = mocap.target_fk(T, M, hips); k = f_from - res.frames[0]
    for side in ('Left', 'Right'):
        tgt = P[:, T.map[side + 'Foot']].copy(); tgt[k:] = tgt[k]
        M = mocap.leg_ik(T, M, hips, side, tgt, P); P = mocap.target_fk(T, M, hips)
    res.M = M
    mocap.write_action(T, M, hips, res.frames[0], res.action.name if res.action else 'mocap')
    res.action = arm.animation_data.action
    log('pin_feet from frame %d' % f_from)


def elbow_down(arm, res):
    """mx_thankful retargets with the elbow lifted out to shoulder height while the hand is on her chest. A real
    hand-on-heart keeps the elbow down by the ribs: same wrist point and hand rotation, elbow re-solved (two-bone IK)
    toward a point below and a little out from the shoulder, faded in/out with how far the wrist is raised."""
    T, M, hips = res.T, res.M, res.hips
    P = mocap.target_fk(T, M, hips); n = len(M)
    up = np.array([0, 0, 1.0])
    for side in ('Left', 'Right'):
        ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
        wz = P[:, ih, 2]; rest = np.median(wz[:int(T_THANK * FPS) - 20])
        w = np.clip((wz - rest - 0.08) / 0.18, 0, 1); w = np.clip(mocap.smooth(w, 4.0) * 1.15, 0, 1)
        if w.max() < 0.05: continue
        sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
        outv = sh - P[:, T.map['Spine2']]; outv[:, 2] = 0; outv /= np.linalg.norm(outv, axis=1, keepdims=True) + 1e-9
        pole = sh - up * 0.40 + outv * 0.16
        new_el, new_wr = mocap.two_bone_ik(sh, el, wr, wr, pole)
        M2 = M.copy()
        R1 = mocap.swing(el - sh, new_el - sh)
        el1 = sh + np.einsum('fij,fj->fi', R1, el - sh); wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
        R2 = mocap.swing(wr1 - el1, new_wr - el1)
        M2[:, ia] = R1 @ M[:, ia]; M2[:, ie] = R2 @ R1 @ M[:, ie]
        M = M.copy()
        for i in (ia, ie): M[:, i] = mocap.slerp_mats(M[:, i], M2[:, i], w[:, None] if False else w)
        log('elbow_down %s: frames raised %d, max w %.2f, elbow drop max %.2f m' % (side, int((w > 0.05).sum()), w.max(), float((el[:, 2] - new_el[:, 2]).max())))
    res.M = M
    mocap.write_action(T, M, hips, res.frames[0], res.action.name if res.action else 'mocap')
    res.action = arm.animation_data.action


def gorilla_face(g, f):
    """front-most skin point of the gorilla's face at frame f (the head is skinned to Spine2)"""
    bpy.context.scene.frame_set(f)
    me = g['ms'][0]; dg = bpy.context.evaluated_depsgraph_get(); oe = me.evaluated_get(dg); mm = oe.to_mesh()
    P = np.array([tuple(me.matrix_world @ v.co) for v in mm.vertices]); oe.to_mesh_clear()
    lo, hi = P.min(0), P.max(0); H = hi[2] - lo[2]
    band = P[P[:, 2] > lo[2] + 0.62 * H]
    fy = band[:, 1].min(); front = band[band[:, 1] < fy + 0.08 * H]
    return Vector((front[:, 0].mean(), fy, front[:, 2].mean() + 0.03 * H)), H


def light(name, kind, loc, tgt, energy, size=1.0, color=(1, 1, 1), glossy=False, shadow=True):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size
    else: d.shadow_soft_size = size
    d.use_shadow = shadow
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_glossy = glossy; o.visible_camera = False; o.visible_transmission = False
    return o


def build_scene():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS
    S = Z.build((0, 0, 0)); Z.look(sc); K.render_settings(sc, samples=64)
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    dress_corridor(S)
    floors = S['floor_objects']
    log('set built', round(time.time() - t0, 1))
    n_sec = (F1 - F0 + 1) / FPS + 0.5
    TA3 = take('A3')[1]                     # A3 = "four months later": the bigger baby and the people appear

    # ---- gorillas: mother crouched in the nest; the newborn between her hands (A1-A2); the 4-month baby by the glass (A3-)
    nb = C.gorilla(NEWBORN_SCALE, name='NewbornBokito'); sc.render.fps = FPS
    if NB_REGULAR:
        # Solo, round 6b: the regular gorilla model, just smaller, in a natural crouch on the straw (slow ape_crouch,
        # the same moves as the older baby), alone
        sq = mocap.Sequence(fps=FPS); sq.add('ape_crouch', start=1.0, end=1.0 + n_sec * 0.5, speed=0.5)
        rn = bk_gorilla.animate(nb, sq, at=NB_AT, heading=NB_HEADING, fps=FPS, floor=ray_down(floors, *NB_AT), reach=0.5, down=0.35)
        import bk_motion_scan          # motion scan: his right hand popped on f19-40 (fist re-plants)
        bk_motion_scan.smooth_bones(nb['arm'], ('Hand',), F0, fr(take('A3')[1]), 2.5)
    else:
        babyfy(nb, NEWBORN_SCALE, head_k=float(os.environ.get('NB_HEAD', 1.9)), limb_k=0.62, leg_k=0.72, crest=0.0)
        nb0 = float(os.environ.get('NB_START', 1.1))      # clip time where his head is up (face to camera at frame 0)
        sq = mocap.Sequence(fps=FPS); sq.add(NB_CLIP, start=nb0, end=nb0 + n_sec * 0.6, speed=0.6)     # he squirms
        rn = mocap.apply(nb['arm'], sq, start_frame=1, at=(0.0, 0.0), heading=0.0, floor_z=0.0, plant_feet=False)
        calm_newborn(rn)                   # a newborn hardly moves: arms held still in front of him, slow gentle squirm
    import bk_motion_scan
    if WITH_MOTHER:
        # (round 5) she sits hunched and holds the newborn against her chest, her two hands round him
        mom = C.gorilla(MOM_SCALE, name='MotherGorilla'); sc.render.fps = FPS
        zm = ray_down(floors, *MOM_AT)
        sm = mocap.Sequence(fps=FPS); sm.add(MOM_CLIP, start=0.3, end=0.3 + n_sec * 0.55, speed=0.55)
        rm = bk_gorilla.animate(mom, sm, at=MOM_AT, heading=MOM_HEAD, fps=FPS, floor=zm + 0.012, reach=0.5, down=0.35, hold=np.zeros(4000))
        cradle(mom, rm, nb, rn)
        bk_motion_scan.smooth_bones(mom['arm'], ('Arm', 'Hand', 'Shoulder'), F0, F1 + 4, 2.5)
        g_jaw_closed(mom)
    else:
        # Solo, round 6: only the baby - alone in the straw nest
        mom, rm = None, None
        if not NB_REGULAR: on_straw(nb, rn, NB_AT, NB_HEADING, floors)
    if not NB_REGULAR: bk_motion_scan.smooth_bones(nb['arm'], ('Arm', 'Hand', 'Shoulder'), F0, F1 + 4, 3.0)
    g_jaw_closed(nb)
    baby = C.gorilla(BABY_SCALE, name='BabyBokito'); sc.render.fps = FPS
    if not NB_REGULAR: babyfy(baby, BABY_SCALE)          # round 6b: the regular model, smaller (no reshaping)
    sb = mocap.Sequence(fps=FPS); sb.add('ape_crouch', start=0.0, end=0.0 + n_sec * 0.5, speed=0.5)     # moving about by the glass
    rb = bk_gorilla.animate(baby, sb, at=BIG_AT, heading=BIG_HEAD, fps=FPS, floor=ray_down(floors, *BIG_AT), reach=0.5, down=0.35)
    g_jaw_closed(baby)
    import bk_motion_scan              # his clip's arms pop at f81-120, while he is still hidden (1996): smooth anyway
    bk_motion_scan.smooth_bones(baby['arm'], ('Arm', 'Hand'), F0, fr(TA3) - 12, 3.0)
    show(nb, F0, fr(TA3) - 1); show(baby, fr(TA3), F1 + 4)

    # ---- Yvonne: hidden in 1996; four months later she walks up to the glass and stops on "Yvonne", stands looking at
    # him (Mixamo idle), and on "fell in love" her hand goes to her heart (Mixamo thankful)
    yv = C.yvonne(); sc.render.fps = FPS
    vs = S['visitor_spot']
    # the walk is a CMU clip and the idle/thankful are Mixamo clips (different skeletons, one Sequence can't blend
    # them): retarget both onto her rig and cross-fade the two results (world bone rotations + hips) over 0.45 s
    j = fr(T_WALK + WALK_SEC) - 1; nbl = int(round(0.45 * FPS))
    sa = mocap.Sequence(fps=FPS)
    sa.add('idle_still', start=0.5, end=0.5 + (fr(T_WALK) - 2) / FPS)
    sa.add('walk_casual', start=0.35, end=2.95, speed=WALK_SPEED, blend=0.4)
    at = (vs.x, vs.y - 2.0)
    for it in range(3):                      # hips at the end of the walk on her spot at the glass
        ra = mocap.apply(yv['arm'], sa, start_frame=1, at=at, heading=YV_HEAD)
        d = np.array([vs.x, vs.y]) - ra.hips[j + 6][:2]
        log('yvonne walk pass %d: start %s, ends %.3f m from her spot' % (it, np.round(at, 2).tolist(), float(np.linalg.norm(d))))
        if np.linalg.norm(d) < 0.01: break
        at = (at[0] + d[0], at[1] + d[1])
    if at[1] < -3.2 + 0.30: log('WARNING her walk starts in the back wall', at)
    sb_ = mocap.Sequence(fps=FPS)
    sb_.add('mx_idle', start=0.5, end=0.5 + (fr(T_THANK) - 1 + int(round(0.45 * FPS))) / FPS)
    sb_.add('mx_thankful', start=0.0, end=3.0, blend=0.45)
    ry = mocap.apply(yv['arm'], sb_, start_frame=1, at=tuple(ra.hips[j + 6][:2]), heading=YV_HEAD)
    M = ry.M.copy(); H = ry.hips.copy()
    M[:j] = ra.M[:j]; H[:j] = ra.hips[:j]
    w = np.array([_sstep(0, 1, (i + 1) / (nbl + 1)) for i in range(nbl)])
    # she stops: the walk slows down (its clock runs slower and slower, so the hips ease to a halt just past her spot)
    # while it fades into the idle - no sudden stop
    idx = j + np.concatenate([[0.0], np.cumsum(1.0 - w[:-1])]); i0 = np.floor(idx).astype(int); u = idx - i0
    Mw = mocap.slerp_mats(ra.M[i0], ra.M[np.minimum(i0 + 1, len(ra.M) - 1)], u[:, None])
    Hw = ra.hips[i0] * (1 - u[:, None]) + ra.hips[np.minimum(i0 + 1, len(ra.M) - 1)] * u[:, None]
    M[j:j + nbl] = mocap.slerp_mats(Mw, ry.M[j:j + nbl], w[:, None])
    H[j:j + nbl] = Hw * (1 - w[:, None]) + ry.hips[j:j + nbl] * w[:, None]
    ry.M, ry.hips = M, H
    mocap.write_action(ry.T, M, H, 1, ry.action.name if ry.action else 'yvonne')
    ry.action = yv['arm'].animation_data.action
    pin_feet(yv['arm'], ry, j + nbl + 1)
    settle_hand(yv, ry)
    mocap.fix_floor(yv['arm'], ry, tol=0.004)
    import bk_motion_scan              # Dec 21 motion scan: walk start/stop steps and the reach to her heart popped
    bk_motion_scan.smooth_bones(yv['arm'], ('Leg', 'Foot', 'Toe'), fr(T_WALK) - 12, j + nbl + 12, 2.0)
    bk_motion_scan.smooth_bones(yv['arm'], ('RightShoulder', 'RightArm', 'RightForeArm', 'RightHand'), fr(T_THANK) - 10, fr(12.7), 2.5)
    show(yv, fr(TA3), F1 + 4)
    # a visitor further along the hall, looking in at the gorillas (seen soft, behind her) - also only "four months later"
    import rt_cast, chars
    rt_cast.TEEN['visitor'] = dict(top=(0.05, 0.11, 0.22), bottom=(0.07, 0.07, 0.08), hair=(0.03, 0.02, 0.015), skin=chars.SKINS[1], h=1.78)
    vr = rt_cast.teen('visitor', name='Visitor'); sc.render.fps = FPS
    vis = dict(arm=vr[1], ms=[o for o in vr[2] if o.type == 'MESH'], face=C.ak_face, kind='teen')
    # Solo, round 6: he moves with purpose, on Solo's clips only: stands (mx_idle), then thinks while he watches the
    # gorillas (mx_thinking: hand to chin), then stands again
    sv = mocap.Sequence(fps=FPS)
    sv.add('mx_idle', start=2.0, end=2.0 + VIS_THINK - 0.033)
    sv.add('mx_thinking', start=0.0, end=4.27, blend=0.5)
    sv.add('mx_idle', start=6.0, end=6.0 + n_sec, blend=0.5)
    rv = mocap.apply(vis['arm'], sv, start_frame=1, at=VIS_AT, heading=172.0)
    a_, b_ = fr(VIS_THINK) - 1, fr(VIS_THINK + 4.27 - 0.5) - 1
    wt = np.array([1.0 - _sstep(a_ - 15, a_ + 15, k) + _sstep(b_ - 15, b_ + 15, k) for k in range(len(rv.M))])
    relax_elbows(vis['arm'], rv, deg=14.0, weight=wt)      # only on the idle stretches (thinking bends them itself)
    pin_feet(vis['arm'], rv, fr(6.0))                      # he stands in one place: no foot slide at the clip joins
    mocap.fix_floor(vis['arm'], rv, tol=0.004)
    bk_motion_scan.smooth_bones(vis['arm'], ('Arm', 'Hand', 'Spine', 'Neck', 'Head', 'Shoulder'), fr(VIS_THINK) - 20, fr(VIS_THINK + 4.3) + 20, 2.0)
    show(vis, fr(TA3), F1 + 4)
    log('mocap done', round(time.time() - t0, 1))

    # ---- where things are
    nbf, _ = gorilla_face(nb, fr(1.5)); bf, bh = gorilla_face(baby, fr(9.0))
    log('newborn face', np.round(tuple(nbf), 3).tolist(), 'baby face', np.round(tuple(bf), 3).tolist())
    aim_head(yv['arm'], bf + Vector((0, 0.05, 0.02)), F0, F1 + 4, max_pitch=YV_PITCH)
    aim_head(vis['arm'], Vector((0.2, 1.6, 0.6)), F0, F1 + 4, weight=0.6, max_pitch=10.0)   # he watches the gorillas too
    hb = head_bone(yv['arm']); yarm = yv['arm']
    def eyes_at(f):
        sc.frame_set(f); e = [(yarm.matrix_world @ yarm.pose.bones[n].head).copy() for n in ('eye.R', 'eye.L')]; return (e[0] + e[1]) / 2
    yf, yf2 = eyes_at(fr(11.0)), eyes_at(fr(14.0))
    log('yvonne eyes', np.round(tuple(yf), 3).tolist(), 'at 14 s', np.round(tuple(yf2), 3).tolist())

    # ---- faces: calm (163040, neutral + blinks) then "fell in love" (163230: the smile part)
    cap = PF + 'facecap_json/20261220_%s.json'
    j1 = smooth_json(cap % '163040', '/tmp/segA_163040.json'); j2 = smooth_json(cap % '163230', '/tmp/segA_163230.json')
    nblk = json.load(open(j1))['frames'][-1]['t']
    f = F0
    while f < fr(T_LOVE) - 8:
        t1 = min(nblk - 0.05, 0.4 + (fr(T_LOVE) - 8 - f) / FPS)
        apply_face.apply(yv, j1, f, src_t0=0.4, src_t1=t1, smooth=0, neutral=(0, 0.4))
        f += int((t1 - 0.4) * FPS) + 1
    apply_face.apply(yv, j2, fr(T_LOVE) - 8, src_t0=1.75, src_t1=3.1, smooth=0, neutral=(0, 0.4), gain=1.0,
                     per_shape_gain={'mouthSmileLeft': 1.45, 'mouthSmileRight': 1.45, 'cheekSquintLeft': 1.4, 'cheekSquintRight': 1.4})
    hold_face(yv, fr(T_LOVE) - 8 + int((3.1 - 1.75) * FPS), F1 + 4)

    # ---- hearts in her eyes (pop in on "fell in love")
    sc.frame_set(fr(T_LOVE))
    eyes = []
    for n in ('eye.R', 'eye.L'):
        pb = yarm.pose.bones[n]; c_ = yarm.matrix_world @ pb.head
        fw = (yarm.matrix_world.to_3x3() @ hb.matrix.to_3x3()) @ hb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
        eyes.append((c_.copy(), fw.normalized()))
    body = next(o for o in yv['ms'] if o.type == 'MESH')
    hearts = FX.heart_eyes(eyes, fr(T_LOVE), None, body=body, rig=yarm, bone=hb.name, gap=HEART_GAP, size_k=HEART_K)

    # ---- lights for her face (through the glass: no shadow rays), the visitors' hall
    light('segA_key_yvonne', 'AREA', yf + Vector((0.75, 0.75, 0.45)), yf, 17.0, 0.9, (1.0, 0.95, 0.9), shadow=False)
    light('segA_fill_yvonne', 'AREA', yf + Vector((-0.5, 0.9, 0.05)), yf, 5.0, 1.2, (0.92, 0.95, 1.0), shadow=False)
    light('segA_rim_yvonne', 'AREA', yf + Vector((-0.6, -1.1, 0.6)), yf, 18.0, 0.8, (1.0, 0.9, 0.78))
    light('segA_corridor_ceiling', 'AREA', Vector((0.0, -1.8, 2.82)), Vector((0.0, -1.8, 0.0)), 90.0, 2.6, (1.0, 0.9, 0.75))
    clear_glass_for_camera(S['glass'])

    # ---- camera: Zack D takes (TAKES.md), one move per take, a jump at each cut
    h = bf - yf; h.z = 0; h.normalize(); p_ = math.radians(YV_PITCH)
    g = Vector((h.x * math.cos(p_), h.y * math.cos(p_), -math.sin(p_)))     # her face's line (head pitched at the baby)
    side = Vector((-h.y, h.x, 0))
    K_ = take_keys(nbf, bf, yf, yf2, g, side)
    cam = build_takes(K_, 'CamA')
    J = take('A4')[2]
    camx = build_takes(K_, 'CamA3x', only='A3', f_from=J, f_to=J + 2)          # DISS: A3 carries on 3 frames past the cut
    camx4 = build_takes(K_, 'CamA4x', only='A4', f_from=J - 3, f_to=J - 1)     # ... and A4 starts 3 frames early
    sc.camera = cam
    # Bokito must read as a gorilla: soft key + rims + top that follow him and the camera (BEATS.md Dec 21)
    for g_, nm in ((mom, 'segA_mother'), (nb, 'segA_newborn'), (baby, 'segA_baby')):
        if g_ is None: continue
        bk_gorilla.light_rig(g_, cam, nm)
    TA3_ = take('A3')[1]
    focus = [(0.0, nbf), (TA3_ - 0.02, nbf), (TA3_, bf), (7.6, bf), (8.35, yf), (12.3, yf), (14.8, yf2)]   # snaps at the cut
    set_dof(cam, focus); set_dof(camx, focus); set_dof(camx4, focus)
    log('scene ready', round(time.time() - t0, 1))
    return dict(S=S, baby=baby, nb=nb, mom=mom, yv=yv, vis=vis, rv=rv, rb=rb, rn=rn, rm=rm, ry=ry, bf=bf, nbf=nbf, yf=yf,
                cam=cam, camx=camx, camx4=camx4, keys=K_, hearts=hearts)


TAKES = [  # (name, t0, t1, out) - TAKES.md
    ('A1', 0.0, 3.0, 'ZOOM'), ('A2', 3.0, 6.4, 'WHIP'), ('A3', 6.4, 9.7, 'DISS'), ('A4', 9.7, 12.3, 'IN'), ('A5', 12.3, 14.7, 'ZOOM')]


def take(name):
    for n, a, b, o in TAKES:
        if n == name: return n, a, fr(a), fr(b) - 1, o


def take_at(f):
    for n, a, b, o in TAKES:
        if fr(a) <= f <= fr(b) - 1: return n
    return TAKES[-1][0]


def hdir(heading):
    h = math.radians(heading); return np.array([math.sin(h), -math.cos(h), 0.0])


def mother_fists(g, f):
    """world positions of the mother's two fists (lowest hand points) at frame f"""
    bpy.context.scene.frame_set(f)
    me = g['ms'][0]; dg = bpy.context.evaluated_depsgraph_get(); oe = me.evaluated_get(dg); mm = oe.to_mesh()
    gi = {vg.index: vg.name.split(':')[-1] for vg in me.vertex_groups}
    out = []
    for side in ('LeftHand', 'RightHand'):
        P = np.array([tuple(me.matrix_world @ v.co) for v, v0 in zip(mm.vertices, me.data.vertices)
                      if any(gi.get(e.group) == side and e.weight > 0.5 for e in v0.groups)])
        out.append(P[P[:, 2] < P[:, 2].min() + 0.04].mean(0))
    oe.to_mesh_clear()
    return np.array(out)


def calm_newborn(rn, hold_frame=int(os.environ.get('NB_HOLD', 0)), sigma=float(os.environ.get('NB_SIGMA', 9.0))):
    """the hunch clip swings his arms and bobs his head like an adult's: hold his arms in one tucked pose (a frame of
    the clip where his hands are in front of him), and slow the rest right down (heavy smoothing)"""
    T = rn.T; M = rn.M.copy()
    if hold_frame <= 0:                # auto: the frame where his hands are tucked closest in to his body
        P = mocap.target_fk(T, M, rn.hips)
        sp = np.linalg.norm(P[:, T.map['LeftHand'], :2] - P[:, T.map['RightHand'], :2], axis=1) \
            + np.abs(P[:, T.map['LeftHand'], 2] - P[:, T.map['Hips'], 2]) * 0.0
        hold_frame = int(np.argmin(sp[:min(len(sp), 300)])) + 1
        log('calm_newborn: arms held as in clip frame %d (hands %.3f m apart)' % (hold_frame, float(sp[hold_frame - 1])))
    arm_idx = [i for n, i in T.map.items() if any(w in n for w in ('Hand', 'Arm', 'Shoulder'))]
    M[:, arm_idx] = M[hold_frame - 1, arm_idx][None]
    M = mocap.smooth(M, sigma)
    U, _, Vt = np.linalg.svd(M); M = U @ Vt
    rn.M = M; rn.hips = mocap.smooth(rn.hips, sigma)
    mocap.write_action(T, M, rn.hips, rn.frames[0], rn.action.name if rn.action else 'newborn')
    rn.action = T.arm.animation_data.action


def on_straw(nb, rn, at, heading, floors):
    """newborn alone: his rig follows the pose from the clip, turned to `heading`, placed at `at` so that his lowest
    point rests on the straw on every frame (no floating, no sinking)"""
    sc = bpy.context.scene; arm = nb['arm']; me = nb['ms'][0]
    zf = ray_down(floors, *at)
    R = Matrix.Rotation(math.radians(heading), 4, 'Z') @ Matrix.Rotation(math.radians(NB_PITCH), 4, 'X')   # + = leans forward
    hip0 = Vector(tuple(float(x) for x in rn.hips[0])); W0 = arm.matrix_world.copy()
    n = min(len(rn.M), F1 + 8); dz = np.zeros(n)
    for i in range(n):
        f = rn.frames[0] + i
        arm.matrix_world = Matrix.Translation(Vector((at[0], at[1], zf))) @ R @ Matrix.Translation(-hip0) @ W0
        arm.keyframe_insert('location', frame=f); arm.keyframe_insert('rotation_euler', frame=f)
    for i in range(n):
        sc.frame_set(rn.frames[0] + i); dg = bpy.context.evaluated_depsgraph_get(); oe = me.evaluated_get(dg); mm = oe.to_mesh()
        dz[i] = zf + 0.004 - min((me.matrix_world @ v.co).z for v in mm.vertices); oe.to_mesh_clear()
    dz = mocap.smooth(dz[:, None], 2.0)[:, 0]
    for fc in arm.animation_data.action.fcurves:
        if fc.data_path == 'location' and fc.array_index == 2:
            for kp in fc.keyframe_points:
                i = int(round(kp.co.x)) - rn.frames[0]
                if 0 <= i < n: kp.co.y += dz[i]; kp.handle_left.y += dz[i]; kp.handle_right.y += dz[i]
    log('on_straw: newborn at %s, lift %.3f..%.3f m' % (np.round(at, 2).tolist(), dz.min(), dz.max()))


def cradle(mom, rm, nb, rn):
    """newborn on his mother's chest: his rig object follows her Spine2 every frame (faces out, the way she faces);
    then her wrists come in to either side of him (arm IK)"""
    sc = bpy.context.scene; arm = nb['arm']; marm = mom['arm']
    T = rm.T; P = mocap.target_fk(T, rm.M, rm.hips)
    fw = Vector(tuple(hdir(MOM_HEAD))); h = math.radians(MOM_HEAD); left = Vector((math.cos(h), math.sin(h), 0))
    R = Matrix.Rotation(h, 4, 'Z')                                   # baby rig faces -Y at heading 0 -> faces her way
    hz = float(rn.hips[0][2]); hip0 = Vector((float(rn.hips[0][0]), float(rn.hips[0][1]), hz))
    n = len(rm.M); spots = []; W0 = arm.matrix_world.copy()
    from mathutils.bvhtree import BVHTree
    def mesh_pts(o):
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); mm = oe.to_mesh()
        V = [o.matrix_world @ v.co for v in mm.vertices]; Pp = [tuple(p.vertices) for p in mm.polygons]; oe.to_mesh_clear()
        return V, Pp
    # his back: how far behind his hips his body reaches (toward her), in his own rig at frame 1
    sc.frame_set(1); V, _ = mesh_pts(nb['ms'][0])
    fw0 = Vector((0, -1, 0)); back = min((v - hip0).dot(fw0) for v in V)          # his rig faces -Y before turning
    # her chest front, in front of Spine2, at a few frames (deepest = safe for all)
    front = 0.0
    for f in range(1, min(n, F1 + 4) + 1, 2):
        sc.frame_set(f); V, Pp = mesh_pts(mom['ms'][0]); bvh = BVHTree.FromPolygons(V, Pp)
        ch = Vector(tuple(P[f - 1, T.map['Spine2']])) - Vector((0, 0, NB_DOWN))
        hit = bvh.ray_cast(ch + fw * 1.2, -fw, 1.2)
        if hit[0] is not None: front = max(front, (hit[0] - ch).dot(fw))
    log('cradle: her chest front %.3f m in front of Spine2, his back %.3f m behind his hips' % (front, -back))
    for i in range(n):
        f = rm.frames[0] + i
        ch = Vector(tuple(P[i, T.map['Spine2']]))
        spot = ch - Vector((0, 0, NB_DOWN)) + fw * (front - back + NB_FWD)
        spots.append(spot)
        arm.matrix_world = Matrix.Translation(spot) @ R @ Matrix.Translation(-hip0) @ W0
        arm.keyframe_insert('location', frame=f); arm.keyframe_insert('rotation_euler', frame=f)
    M = rm.M
    for side, sg in (('Left', 1.0), ('Right', -1.0)):
        tgt = np.array([tuple(sp + left * sg * CUP_W + fw * CUP_FWD - Vector((0, 0, 0.02))) for sp in spots])
        M = mocap.arm_ik(T, M, rm.hips, side, tgt, P); P = mocap.target_fk(T, M, rm.hips)
    rm.M = M
    mocap.write_action(T, M, rm.hips, rm.frames[0], rm.action.name if rm.action else 'mother')
    rm.action = marm.animation_data.action
    log('cradle: his hips at', np.round(tuple(spots[fr(1.5) - 1]), 3).tolist(), 'her wrists',
        np.round(P[fr(1.5) - 1, [T.map['LeftHand'], T.map['RightHand']]], 3).tolist())


def cup_hands(g, res, c_xy):
    """the mother's planted fists come in to either side of the newborn (arm IK, fists keep their height/turn)"""
    T = res.T; P = mocap.target_fk(T, res.M, res.hips); h = math.radians(MOM_HEAD)
    left = np.array([math.cos(h), math.sin(h), 0.0]); fw = hdir(MOM_HEAD)
    M = res.M
    for side, sg in (('Left', 1.0), ('Right', -1.0)):
        cur = P[:, T.map[side + 'Hand']]
        tgt = cur.copy(); want = np.array([c_xy[0], c_xy[1], 0.0]) + left * sg * CUP_W + fw * 0.02
        tgt[:, 0], tgt[:, 1] = want[0], want[1]
        M = mocap.arm_ik(T, M, res.hips, side, tgt, P); P = mocap.target_fk(T, M, res.hips)
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name if res.action else 'mother')
    res.action = g['arm'].animation_data.action
    log('cup_hands: wrists at', np.round(P[fr(1.5) - 1, [T.map['LeftHand'], T.map['RightHand']]], 3).tolist())


def show(c, f_on, f_off):
    """visible (render) only from f_on to f_off"""
    objs = [c['arm']] + [o for o in c['ms']]
    for o in objs:
        for f, v in ((F0, f_on > F0), (f_on, False), (f_off + 1, True)):
            o.hide_render = v; o.keyframe_insert('hide_render', frame=f)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == 'hide_render':
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'


def take_keys(nbf, bf, yf, yf2, g, side):
    """per take: [(t, loc, target, lens, ease)] - one camera move each (TAKES.md); the last key sits past the cut so the
    camera is still moving on the cut frame"""
    V = lambda *a: Vector(a); up = V(0, 0, 1)
    f_nb = Vector(tuple(hdir(NB_HEADING))); s_nb = Vector((-f_nb.y, f_nb.x, 0))
    f_b = Vector(tuple(hdir(BIG_HEAD))); s_b = Vector((-f_b.y, f_b.x, 0))
    # A4 / A5 positions on her face line
    a4_0, a4_1 = yf + g * 1.15, yf + g * 0.64
    def orbit(deg, r, z=0.0, c=yf):
        q = Quaternion((0, 0, 1), math.radians(-deg)); v = q @ (g * r); return c + v + V(0, 0, z)   # + = round to her left side
    return {
        # A1 "In 1996 a baby gorilla was born": newborn in the straw, his mother's hands round him; slow pull-back
        'A1': [(0.0, nbf + f_nb * 0.48 + up * 0.10 + s_nb * 0.03, nbf + up * 0.08, 36, 'lin'),
               (3.5, nbf + f_nb * 1.25 + up * 0.10 + s_nb * 0.22, nbf + up * 0.16, 30, 'lin')],
        # A2 "at the Berlin Zoo. His name was Bokito.": from the visitors' side, drop from high and wide, push to the baby
        'A2': [(3.0, V(1.55, -2.55, 2.45), nbf + V(-0.15, 0.9, 0.25), 24, 'lin'),
               (5.1, V(0.32, -0.58, nbf.z + 0.30), nbf + up * 0.04, 68, 'eo'),
               (6.9, V(0.27, -0.40, nbf.z + 0.27), nbf + up * 0.04, 74, 'lin')],
        # A3 "Four months later, a Dutch woman named Yvonne de Horde": over the baby's shoulder by the glass, she walks
        # up to it; slide round to her, ending on her face (the match-dissolve to A4 holds her eyes in the same spot)
        'A3': [(6.4,) + frame_two(bf - f_b * 0.70 + up * 0.12 + s_b * 0.26, bf - up * 0.06, yf + V(0, 0, -0.35), 1.35) + ('lin',),
               (8.7,) + frame_two(bf - f_b * 0.78 + up * 0.14 + s_b * 0.20, bf - up * 0.06, yf + V(0, 0, 0.16), 1.22) + ('eio',),
               (10.0, yf + g * 2.05 + side * 0.32, yf, 72, 'eio')],
        # A4 "saw him for the first time. And she": slow push in on her eyes along her line of sight (his view)
        'A4': [(9.55, a4_0 + (a4_0 - a4_1) * (0.15 / 2.6), yf, 40 - 8 * 0.15 / 2.6, 'lin'),   # starts a hair early: DISS frames
               (12.3, a4_1, yf, 48, 'lin')],
        # A5 "fell in love. Literally.": arc a little round her face, easing out to show her hand on her heart
        'A5': [(12.3, a4_1, yf, 48, 'lin'),
               (13.1, orbit(-12, 0.88, -0.05, yf.lerp(yf2, 0.5)), yf.lerp(yf2, 0.5) + V(0, 0, -0.14), 44, 'lin'),
               (15.2, orbit(-30, 1.30, -0.09, yf2), yf2 + V(0, 0, -0.17), 38, 'eo')],
    }


def frame_two(cam, p1, p2, margin=1.25):
    """(cam, target, lens) aiming between two points so both are in frame (vertical span * margin)"""
    d1, d2 = (p1 - cam).normalized(), (p2 - cam).normalized()
    tgt = cam + (d1 + d2).normalized()
    ang = math.acos(max(-1.0, min(1.0, d1.dot(d2)))) * margin
    lens = 20.25 / 2 / math.tan(ang / 2)          # 36 mm sensor, 16:9 -> 20.25 mm tall
    return cam, tgt, max(14.0, min(60.0, lens))


def build_takes(K_, name, only=None, f_from=None, f_to=None, sigma=4.0):
    """camera from per-take keys: each take sampled on its own frames and smoothed inside the take (A4+A5 are one
    in-camera move: smoothed together); jumps at the cuts"""
    groups = [['A1'], ['A2'], ['A3'], ['A4', 'A5']]
    rows = {}
    for grp in groups:
        if only and only not in grp: continue
        fa = take(grp[0])[2]; fb = take(grp[-1])[3] if grp[-1] != TAKES[-1][0] else F1 + 4
        if only: fa, fb = f_from, f_to
        T_ = [(f - 1) / FPS for f in range(fa, fb + 1)]
        def kk(t):
            if len(grp) == 1: return grp[0]
            return grp[0] if t < take(grp[1])[1] else grp[1]
        Ss = [bk_cam.sample(K_[kk(t)], t) for t in T_]
        L = np.array([tuple(a[0]) for a in Ss]); G = np.array([tuple(a[1]) for a in Ss]); N = np.array([a[2] for a in Ss])
        if True:                     # smooth within the take (no stop/start at a middle key); never across a cut
            pad = int(3 * sigma)
            def sm(x):
                if x.ndim == 1: x = x[:, None]; one = True
                else: one = False
                v0, v1 = x[1] - x[0], x[-1] - x[-2]
                x2 = np.concatenate([x[0] - v0 * np.arange(pad, 0, -1)[:, None], x, x[-1] + v1 * np.arange(1, pad + 1)[:, None]])
                y = mocap.smooth(x2, sigma)[pad:-pad]; return y[:, 0] if one else y
            L, G, N = sm(L), sm(G), sm(N)
        for i, f in enumerate(range(fa, fb + 1)): rows[f] = (L[i], G[i], N[i])
    cd = bpy.data.cameras.new(name); cd.sensor_width = 36.0; cd.clip_start = 0.02; cd.clip_end = 3000
    cam = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(cam)
    cam.rotation_mode = 'QUATERNION'
    for f in sorted(rows):
        l, t, n = rows[f]; l, t = Vector(tuple(l)), Vector(tuple(t))
        cam.location = l; cam.rotation_quaternion = (t - l).to_track_quat('-Z', 'Y'); cd.lens = float(n)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cd.keyframe_insert('lens', frame=f)
    for fc in list(cam.animation_data.action.fcurves) + list(cd.animation_data.action.fcurves):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'      # exact per-frame values, jumps at cuts
    return cam


def _sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def babyfy(g, s, head_k=float(os.environ.get('BABY_HEAD', 1.38)), limb_k=0.80, leg_k=0.86, crest=0.35):
    """the repo gorilla is a silverback: give the baby a baby's build in its rest mesh (before any motion) -
    a bigger, rounder head without the adult crest, and thinner arms and legs (an infant has no muscle mass yet).
    Numbers are in the gorilla's scale-1 rest space (bk_cast.gorilla(1.0) world, 1.85 m hunched)."""
    me = g['ms'][0]; arm = g['arm']; mw = me.matrix_world; mi = mw.inverted()
    bpy.context.view_layer.update()
    B = {b.name.split(':')[-1]: ((arm.matrix_world @ b.head_local) / s, (arm.matrix_world @ b.tail_local) / s) for b in arm.data.bones}
    gi = {vg.index: vg.name.split(':')[-1] for vg in me.vertex_groups}
    hc = Vector((-0.012, -0.17, 1.72))
    chains = {}
    for side in ('Left', 'Right'):
        chains[side + 'A'] = ([B[side + 'Arm'][0], B[side + 'ForeArm'][0], B[side + 'Hand'][0], B[side + 'Hand'][1]], (side + 'Arm', side + 'ForeArm', side + 'Hand'), limb_k)
        chains[side + 'L'] = ([B[side + 'UpLeg'][0], B[side + 'Leg'][0], B[side + 'Foot'][0]], (side + 'UpLeg', side + 'Leg'), leg_k)
    def closest_on(poly, p):
        best = None
        for a, b in zip(poly, poly[1:]):
            ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.dot(ab)))); q = a + ab * t
            if best is None or (p - q).length < (p - best).length: best = q
        return best
    n_h = n_l = 0
    for v in me.data.vertices:
        p = (mw @ v.co) / s; ws = {gi[e.group]: e.weight for e in v.groups if e.group in gi}
        q = p.copy()
        # limbs: pull toward the bone line
        for key, (poly, groups, k) in chains.items():
            w = sum(ws.get(gn, 0.0) for gn in groups)
            if w > 0.05:
                c = closest_on(poly, p); q = c + (q - c) * (1 - (1 - k) * min(1.0, w)); n_l += 1
        # head: flatten the crest, then scale up round the skull centre (front of the body only, not the back hump)
        d = (p - hc).length
        wh = (1 - _sstep(0.17, 0.30, d)) * (1 - _sstep(-0.10, 0.04, p.y)) * _sstep(1.50, 1.62, p.z)
        if wh > 0:
            if q.z > 1.80: q.z = 1.80 + (q.z - 1.80) * (1 - (1 - crest) * wh)
            q = hc + (q - hc) * (1 + (head_k - 1) * wh); n_h += 1
        v.co = mi @ (q * s)
    me.data.update()
    log('babyfy: head verts %d, limb verts %d' % (n_h, n_l))


def dress_corridor(S):
    """Solo (Dec 21): the wall behind Yvonne should look like a real zoo visitors' hall, same framing. Built here for
    this segment only (no text/signs): warm plaster above oak slat panelling with a cap rail, a wooden handrail,
    a slatted bench facing the glass, two concrete planters with Poly Haven plants, three warm ceiling spots on the wall."""
    import zoo_rotterdam as ZR
    B = K.B
    CY0, CX0, CX1, CH = Z.CY0, Z.CX0, Z.CX1, Z.CH
    for o in list(bpy.data.objects):          # the set's own rail (replaced: the slats sit where its brackets were)
        if o.name.startswith(('zb_handrail', 'zb_rail_bracket', 'zb_rail_rose')): bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.data.collections.new('segA_corridor_dressing'); bpy.context.scene.collection.children.link(coll)
    def put(o):
        for c in list(o.users_collection): c.objects.unlink(o)
        coll.objects.link(o); return o
    # warm plaster on the back wall (the set's dark green-grey reads as a blank wall)
    back = bpy.data.objects.get('zb_corridor_back')
    warm = Z.plaster_material('segA_corridor_plaster', (0.46, 0.38, 0.29), rough=0.9)
    for o in bpy.data.objects:
        if o.name.startswith(('zb_corridor_back', 'zb_corridor_end', 'zb_corridor_front')) and o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(warm)
    # oak slat panelling 0-1.15 m: vertical boards 9 cm, 1 cm shadow gaps, on a dark backing
    oak = B.new_mat('segA_oak'); m, nt, b = oak
    tc = K.node(nt, 'ShaderNodeTexCoord'); mp = K.node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14.0, 14.0, 0.8)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    gr = K.node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=12.0, Roughness=0.65); nt.links.new(mp.outputs[0], gr.inputs['Vector'])
    nt.links.new(K.mixc(nt, (0.24, 0.13, 0.06), (0.40, 0.25, 0.13), gr.outputs['Fac']), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    dark = B.paint_material('segA_slat_backing', (0.03, 0.025, 0.02), wear=0.0)
    put(K.box('segA_slat_backing', CX0, CX1, CY0, CY0 + 0.008, 0.10, 1.15, mat=dark, bev=0))
    boxes = []; x = CX0 + 0.05
    while x < CX1 - 0.1:
        boxes.append((x, x + 0.09, CY0 + 0.008, CY0 + 0.028, 0.10, 1.15)); x += 0.10
    sl = put(B.boxes_obj('segA_slats', boxes, bev=0.003)); sl.data.materials.append(m)
    put(K.box('segA_cap_rail', CX0, CX1, CY0, CY0 + 0.05, 1.15, 1.19, mat=m, bev=0.006))
    # handrail: round oak rail on short steel brackets, 0.92 m
    steel = B.steel_material()
    put(K.log_between('segA_handrail', (CX0 + 0.3, CY0 + 0.10, 0.92), (CX1 - 0.3, CY0 + 0.10, 0.92), 0.024, K.wood_material('segA_rail_wood', peeled=1.0), seed=3, taper=0.0, ring=16))
    x = CX0 + 0.8
    while x < CX1 - 0.5:
        put(K.tube('segA_rail_bracket', (x, CY0 + 0.028, 0.88), (x, CY0 + 0.10, 0.88), 0.008, mat=steel))
        put(K.tube('segA_rail_bracket_up', (x, CY0 + 0.10, 0.876), (x, CY0 + 0.10, 0.897), 0.008, mat=steel))
        x += 1.5
    # bench on her left (camera right), its back to the wall, facing the glass
    for o in ZR.bench(-1.55, CY0 + 0.40, steel): put(o)
    # planters: board-marked concrete boxes with soil and a plant
    conc = B.concrete_material('segA_planter_conc', grime=False)
    soil = B.new_mat('segA_soil'); soil[2].inputs['Base Color'].default_value = (0.05, 0.035, 0.025, 1); soil[2].inputs['Roughness'].default_value = 0.95
    libs = {}
    for name, part in (('pachira_aquatica_01', 'c'), ('calathea_orbifolia_01', 'a')):
        objs = B.import_ph(name); by = {o.name: o for o in objs}
        sel = [o for n, o in by.items() if o.type == 'MESH' and n.startswith(name) and n.endswith('_' + part)]
        libs[name] = B._bake(sel, f'segA_lib_{name}', base_mode='zero')
        for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    for (px, plant, hgt) in ((2.05, 'pachira_aquatica_01', 1.55), (-2.75, 'calathea_orbifolia_01', 0.75), (2.9, 'calathea_orbifolia_01', 0.7)):
        py = CY0 + 0.34
        put(K.box('segA_planter', px - 0.26, px + 0.26, py - 0.24, py + 0.24, 0.0, 0.52, mat=conc, bev=0.015))
        put(K.box('segA_planter_soil', px - 0.22, px + 0.22, py - 0.20, py + 0.20, 0.44, 0.49, mat=soil[0], bev=0.005))
        e = B.inst(libs[plant], (px, py, 0.49), rot=0.7 * px, s=1.0); put(e)
        # scale the plant to its height
        lo = min((v.co.z for o in libs[plant].objects for v in o.data.vertices)); hi = max((v.co.z for o in libs[plant].objects for v in o.data.vertices))
        e.scale = (hgt / max(1e-3, hi - lo),) * 3
    # warm ceiling spots washing the wall (fixtures visible: small black cans on the ceiling)
    blk = B.paint_material('segA_spot_paint', (0.02, 0.02, 0.022), wear=0.0)
    for x in (-2.4, -0.8, 0.8, 2.4):
        L = bpy.data.lights.new('segA_wallwash', 'SPOT'); L.energy = 55.0; L.spot_size = math.radians(55); L.spot_blend = 0.8
        L.color = (1.0, 0.80, 0.56); L.shadow_soft_size = 0.03
        o = bpy.data.objects.new('segA_wallwash', L); coll.objects.link(o); o.location = (x, CY0 + 0.75, CH - 0.12)
        o.rotation_euler = (Vector((x, CY0 + 0.05, 1.1)) - o.location).to_track_quat('-Z', 'Y').to_euler()
        can = put(K.tube('segA_spot_can', (x, CY0 + 0.75, CH - 0.10), (x, CY0 + 0.69, CH - 0.19), 0.045, mat=blk))
        put(K.tube('segA_spot_stem', (x, CY0 + 0.75, CH), (x, CY0 + 0.75, CH - 0.09), 0.008, mat=steel))
    S['dressing'] = coll


def clear_glass_for_camera(glass, keep=float(os.environ.get('GLASS_KEEP', 0.07))):
    """we film her THROUGH the centre pane from 0.4 m: the full reflection of the bright enclosure veils her face. For
    camera rays only, the pane is mostly see-through (keep = how much of the real glass look stays); its shadows,
    lighting and look from other angles are unchanged."""
    for sl in glass.material_slots:
        m = sl.material
        if not m or getattr(m, '_segA', False): continue
        m2 = m.copy(); m2.name = m.name + '_segA'; sl.material = m2
        nt = m2.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        src = out.inputs['Surface'].links[0].from_socket
        lp = nt.nodes.new('ShaderNodeLightPath'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1.0 - keep
        nt.links.new(lp.outputs['Is Camera Ray'], mul.inputs[0])
        mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mul.outputs[0], mx.inputs[0])
        nt.links.new(src, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])


def g_jaw_closed(g):
    """keep the gorillas' mouths shut (the model's rest pose shows the teeth)"""
    arm = g['arm']; jb = arm.pose.bones.get('Jaw')
    if not jb: return
    act = arm.animation_data.action if arm.animation_data else None
    if act:
        for fc in list(act.fcurves):
            if '"Jaw"' in fc.data_path: act.fcurves.remove(fc)
    jb.rotation_mode = 'XYZ'; jb.rotation_euler = (math.radians(JAW_SHUT), 0, 0)
    jb.keyframe_insert('rotation_euler', frame=F0)


def hold_face(c, f_from, f_to):
    """hold every face key / face bone at its value on f_from up to f_to"""
    sc = bpy.context.scene; sc.frame_set(f_from)
    for o in c['ms']:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if not sk or not sk.animation_data or not sk.animation_data.action: continue
        for fc in sk.animation_data.action.fcurves:
            v = fc.evaluate(f_from)
            for f in (f_from + 1, f_to): fc.keyframe_points.insert(f, v)
    arm = c['arm']; act = arm.animation_data.action
    for fc in act.fcurves:
        if any(k in fc.data_path for k in ('Mouth', 'Eyebrow', 'Upperlip', 'MJaw', 'Lip')):
            v = fc.evaluate(f_from)
            for f in (f_from + 1, f_to): fc.keyframe_points.insert(f, v)


def set_dof(cam, focus, fstop=float(os.environ.get('FSTOP', 4.0))):
    """focus follows what the voice names: [(t, point)] - held between points, pulled smoothly where they change"""
    d = cam.data; d.dof.use_dof = True; d.dof.aperture_fstop = fstop
    sc = bpy.context.scene
    for f in sorted({int(round(kp.co.x)) for fc in cam.animation_data.action.fcurves for kp in fc.keyframe_points}):
        t = (f - 1) / FPS
        p = focus[0][1]
        for (ta, pa), (tb, pb) in zip(focus, focus[1:]):
            if ta <= t <= tb:
                w = _sstep(ta, tb, t) if (pa - pb).length > 1e-6 else 0.0
                p = pa.lerp(pb, w); break
            if t > tb: p = pb
        sc.frame_set(f)
        d.dof.focus_distance = (cam.matrix_world.translation - p).length
        d.dof.keyframe_insert('focus_distance', frame=f)


def setup_render(sc, pct=100, samples=64):
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = pct
    sc.cycles.samples = samples; sc.render.use_motion_blur = False
    sc.render.image_settings.file_format = 'PNG'


def render_at(sc, f, path):
    sc.frame_set(f); sc.render.filepath = path
    t = time.time(); bpy.ops.render.render(write_still=True)
    log('RENDERED', path, round(time.time() - t, 1), 's')


def to_jpg(png, jpg):
    from PIL import Image
    Image.open(png).convert('RGB').save(jpg, quality=90)


STILL_LIST = [  # (t, what) - one low-quality still per take (TAKES.md), mid-take
    (1.5, 'A1_baby_alone_in_straw'), (5.1, 'A2_his_name_was_bokito'), (8.7, 'A3_yvonne_stops_visitor_thinking'),
    (11.0, 'A4_her_eyes'), (13.5, 'A5_fell_in_love_hearts'),
]


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['stills']
    mode = argv[0]
    R = build_scene(); sc = bpy.context.scene
    if mode == 'proto':
        pct, smp = int(argv[1]), int(argv[2]); setup_render(sc, pct, smp)
        for t in [float(a) for a in argv[3:]]:
            p = '/tmp/segA_proto_%05.2f.png' % t; render_at(sc, fr(t), p)
            to_jpg(p, WIP + 'segA_proto_%05.2fs.jpg' % t)
    elif mode == 'stills':
        setup_render(sc, int(os.environ.get('PCT', 50)), int(os.environ.get('SAMPLES', 16)))     # Solo: tests low quality, HQ only for the final
        only = [float(a) for a in argv[1:]]
        for t, what in STILL_LIST:
            if only and t not in only: continue
            p = STILLS + 'segA_%05.2fs_%s.png' % (t, what); render_at(sc, fr(t), p)
            to_jpg(p, WIP + 'segA_%05.2fs_%s.jpg' % (t, what))
    elif mode == 'frames':
        f0, f1, outd = int(argv[1]), int(argv[2]), argv[3]; pct = int(argv[4]) if len(argv) > 4 else 100
        os.makedirs(outd, exist_ok=True); setup_render(sc, pct, int(os.environ.get('SAMPLES', 64)))
        for f in range(f0, f1 + 1):
            p = os.path.join(outd, '%05d.png' % f)      # BEATS.md: frames/<X>/NNNNN.png
            if os.path.exists(p): continue
            render_at(sc, f, p)
    elif mode == 'xfade':
        # TAKES.md A3 -> A4 DISS at J = frame 292: frames/ holds A3 for f < J and A4 for f >= J; xfade/ holds the other
        # side: A4's camera on 289-291 and A3's camera on 292-294 (ASSEMBLY.md)
        outd = argv[1]; pct = int(argv[2]) if len(argv) > 2 else 100
        os.makedirs(outd, exist_ok=True); setup_render(sc, pct, int(os.environ.get('SAMPLES', 64)))
        J = take('A4')[2]
        for cam, fs in ((R['camx4'], range(J - 3, J)), (R['camx'], range(J, J + 3))):
            sc.camera = cam
            for f in fs:
                p = os.path.join(outd, '%05d.png' % f)
                if not os.path.exists(p): render_at(sc, f, p)
        sc.camera = R['cam']
    elif mode == 'scan':
        import seg_A_scan, bk_motion_scan
        seg_A_scan.run(R)
        probs = bk_motion_scan.scan(F0, F1)
        open(PF + 'seg_A/motion_scan_A.txt', 'w').write('MOTION SCAN frames %d-%d: %d problems\n' % (F0, F1, len(probs)) +
            ''.join('  %-6s %-14s %-24s f%d-%d  worst %.1f\n' % m for m in probs))
    elif mode == 'exec':
        exec(open(argv[1]).read())
    elif mode == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath=argv[1])
    sys.stdout.flush(); os._exit(0)
