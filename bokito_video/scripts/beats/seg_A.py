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
T_END = 14.3; F0, F1 = 1, fr(T_END) + 6          # + the 6-frame dissolve into segment B
T_THANK = float(os.environ.get('T_THANK', 11.85))   # her hands come up to her chest (mx_thankful starts)
T_LOVE = 12.3                                     # "fell in love": hearts pop + smile

# staging (world = set local, origin 0)
BABY_AT, BABY_HEAD = (0.13, 2.35), 0.0           # faces the glass (-Y)
BABY_SCALE = float(os.environ.get('BABY_SCALE', 0.30))
MOM_AT, MOM_HEAD = (-0.40, 2.75), 40.0           # faces the baby / the glass           # beside him on his left, turned toward him / the glass
MOM_SCALE = 0.86
YV_HEAD = 180.0
YV_PITCH = float(os.environ.get('YV_PITCH', 13.0))   # deg her head looks down at the baby (her eyes do the rest)
HEART_GAP = float(os.environ.get('HEART_GAP', 0.006))   # m in front of the cornea: clears the lids when she smiles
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

    # ---- cast
    baby = C.gorilla(BABY_SCALE, name='BabyBokito'); sc.render.fps = FPS
    babyfy(baby, BABY_SCALE)
    mom = C.gorilla(MOM_SCALE, name='MotherGorilla'); sc.render.fps = FPS
    yv = C.yvonne(); sc.render.fps = FPS
    for o in [baby['arm'], mom['arm'], yv['arm']]: o.animation_data_clear() if o.animation_data else None

    zb = ray_down(floors, *BABY_AT); zm = ray_down(floors, *MOM_AT)
    log('straw z baby %.3f mother %.3f' % (zb, zm))
    n_sec = (F1 - F0 + 1) / FPS + 0.3
    sq = mocap.Sequence(fps=FPS); sq.add('ape_crouch', start=0.0, end=0.0 + n_sec * 0.5, speed=0.5)
    rb = bk_gorilla.animate(baby, sq, at=BABY_AT, heading=BABY_HEAD, fps=FPS, floor=zb, reach=0.5, down=0.35)
    sm = mocap.Sequence(fps=FPS); sm.add('ape_crouch', start=0.3, end=0.3 + n_sec * 0.55, speed=0.55)
    rm = bk_gorilla.animate(mom, sm, at=MOM_AT, heading=MOM_HEAD, fps=FPS, floor=zm, reach=0.5, down=0.35)
    for g in (baby, mom):
        g_jaw_closed(g)

    # Solo's Mixamo picks: mx_idle while she stands staring, mx_thankful (hands to her chest) as she falls in love.
    # Sequence.add puts a clip's first frame at len(previous) - blend, so the idle runs to T_THANK + blend.
    nb = int(round(0.45 * FPS)); n_idle = int(round(T_THANK * FPS)) + nb
    sy = mocap.Sequence(fps=FPS); sy.add('mx_idle', start=0.5, end=0.5 + (n_idle - 1) / FPS)
    sy.add('mx_thankful', start=0.0, end=3.0, blend=0.45)
    vs = S['visitor_spot']
    ry = mocap.apply(yv['arm'], sy, start_frame=1, at=(vs.x, vs.y), heading=YV_HEAD)
    elbow_down(yv['arm'], ry)
    pin_feet(yv['arm'], ry, fr(T_THANK) - 8)
    mocap.fix_floor(yv['arm'], ry, tol=0.004)
    # a visitor further along the hall, looking in at the gorillas (seen soft, behind her)
    import rt_cast, chars
    rt_cast.TEEN['visitor'] = dict(top=(0.05, 0.11, 0.22), bottom=(0.07, 0.07, 0.08), hair=(0.03, 0.02, 0.015), skin=chars.SKINS[1], h=1.78)
    vr = rt_cast.teen('visitor', name='Visitor'); sc.render.fps = FPS
    vis = dict(arm=vr[1], ms=[o for o in vr[2] if o.type == 'MESH'], face=C.ak_face, kind='teen')
    sv = mocap.Sequence(fps=FPS); sv.add('mx_idle', start=2.0, end=2.0 + n_sec * 0.85, speed=0.85)
    rv = mocap.apply(vis['arm'], sv, start_frame=1, at=VIS_AT, heading=172.0)
    mocap.fix_floor(vis['arm'], rv, tol=0.004)
    log('mocap done', round(time.time() - t0, 1))

    # ---- where things are
    bf, bh = gorilla_face(baby, fr(9.0))
    log('baby face', tuple(round(v, 3) for v in bf), 'height', round(bh, 3))
    aim_head(yv['arm'], bf + Vector((0, 0.05, 0.02)), F0, F1, max_pitch=YV_PITCH)
    aim_head(vis['arm'], Vector((-0.2, 2.6, 0.7)), F0, F1, weight=0.8, max_pitch=10.0)   # he watches the gorillas too
    sc.frame_set(fr(11.0))
    hb = head_bone(yv['arm']); yarm = yv['arm']
    eyes = [(yarm.matrix_world @ yarm.pose.bones[n].head).copy() for n in ('eye.R', 'eye.L')]
    yf = (eyes[0] + eyes[1]) / 2
    sc.frame_set(fr(14.0))      # mx_thankful bows her a little: the close-up keys frame her eyes where they are then
    e2 = [(yarm.matrix_world @ yarm.pose.bones[n].head).copy() for n in ('eye.R', 'eye.L')]
    yf2 = (e2[0] + e2[1]) / 2
    log('yvonne eyes', tuple(round(v, 3) for v in yf), 'at 14 s', tuple(round(v, 3) for v in yf2))

    # ---- faces: calm (163040, neutral + blinks) then "fell in love" (163230: pucker -> smile; we use the smile part)
    cap = PF + 'facecap_json/20261220_%s.json'
    j1 = smooth_json(cap % '163040', '/tmp/segA_163040.json'); j2 = smooth_json(cap % '163230', '/tmp/segA_163230.json')
    nblk = json.load(open(j1))['frames'][-1]['t']
    f = F0
    while f < fr(T_LOVE) - 8:                       # loop the calm clip (it has 2 blinks) up to the smile
        t1 = min(nblk - 0.05, 0.4 + (fr(T_LOVE) - 8 - f) / FPS)
        apply_face.apply(yv, j1, f, src_t0=0.4, src_t1=t1, smooth=0, neutral=(0, 0.4))
        f += int((t1 - 0.4) * FPS) + 1
    apply_face.apply(yv, j2, fr(T_LOVE) - 8, src_t0=1.75, src_t1=3.1, smooth=0, neutral=(0, 0.4), gain=1.0,
                     per_shape_gain={'mouthSmileLeft': 1.45, 'mouthSmileRight': 1.45, 'cheekSquintLeft': 1.4, 'cheekSquintRight': 1.4})
    hold_face(yv, fr(T_LOVE) - 8 + int((3.1 - 1.75) * FPS), F1)

    # ---- hearts in her eyes (pop in on "fell in love")
    sc.frame_set(fr(T_LOVE))
    eyes = []
    for n in ('eye.R', 'eye.L'):
        pb = yarm.pose.bones[n]; c_ = yarm.matrix_world @ pb.head
        fw = (yarm.matrix_world.to_3x3() @ hb.matrix.to_3x3()) @ hb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
        eyes.append((c_.copy(), fw.normalized()))
    body = next(o for o in yv['ms'] if o.type == 'MESH')
    hearts = FX.heart_eyes(eyes, fr(T_LOVE), None, body=body, rig=yarm, bone=hb.name, gap=HEART_GAP)

    # ---- light: soft fills so faces read (no reflections in the glass: glossy-invisible)
    # her key/fill shine through the glass: no shadow rays (the pane's shadow pass left a pale wedge on her forehead)
    light('segA_key_yvonne', 'AREA', yf + Vector((0.75, 0.75, 0.45)), yf, 17.0, 0.9, (1.0, 0.95, 0.9), shadow=False)
    light('segA_fill_yvonne', 'AREA', yf + Vector((-0.5, 0.9, 0.05)), yf, 5.0, 1.2, (0.92, 0.95, 1.0), shadow=False)
    light('segA_rim_yvonne', 'AREA', yf + Vector((-0.6, -1.1, 0.6)), yf, 18.0, 0.8, (1.0, 0.9, 0.78))
    # the visitors' corridor: its own dim downlights leave it near black behind her - light it like a lit public hall
    light('segA_corridor_ceiling', 'AREA', Vector((0.0, -1.8, 2.82)), Vector((0.0, -1.8, 0.0)), 90.0, 2.6, (1.0, 0.9, 0.75))
    light('segA_fill_baby', 'AREA', bf + Vector((0.45, -1.1, 0.45)), bf, 24.0, 0.9, (1.0, 0.96, 0.9))

    clear_glass_for_camera(S['glass'])

    # ---- camera
    h = bf - yf; h.z = 0; h.normalize(); p_ = math.radians(YV_PITCH)
    g = Vector((h.x * math.cos(p_), h.y * math.cos(p_), -math.sin(p_)))     # along her face (head pitched down at him)
    keys = cam_keys(bf, yf, g, yf2)
    cam = build_cam(keys, F0, F1)
    log('scene ready', round(time.time() - t0, 1))
    set_dof(cam, bf, yf)
    return dict(S=S, baby=baby, mom=mom, yv=yv, vis=vis, rv=rv, rb=rb, rm=rm, ry=ry, bf=bf, yf=yf, cam=cam, keys=keys, hearts=hearts)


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


def cam_keys(bf, yf, g, yf2=None):
    yf2 = yf if yf2 is None else yf2
    V = lambda *a: Vector(a)
    mid = bf.lerp(yf, 0.6) + Vector((0, 0, 0.1))
    side = V(1, 0, 0)
    return [
        # frame 0: close on the baby's face in the straw (his mother's arm beside him for scale), already easing back
        (0.0, bf + V(0.12, -0.78, 0.02), bf + V(-0.10, 0, -0.08), 36),
        (1.3, bf + V(0.18, -0.95, 0.08), bf + V(-0.12, 0, -0.07), 34, 'lin'),
        # "born at the Berlin Zoo": rise and pull back to the whole gorilla house (mother beside him, logs, skylights)
        (3.5, V(1.95, 0.40, 2.25), V(-0.55, 3.35, 0.55), 24, 'eo'),
        (4.2, V(1.84, 0.49, 2.19), V(-0.51, 3.31, 0.55), 24, 'lin'),
        # "his name was Bokito": push back in on the baby
        (5.6, bf + V(0.40, -0.82, 0.22), bf, 40, 'eo'),
        (6.4, bf + V(0.38, -0.74, 0.20), bf, 41, 'lin'),
        # "four months later": crane up and over the baby, looking down on him tucked under his mother
        (7.35, bf + V(0.22, 0.02, 0.92), bf + V(0, -0.04, -0.06), 30),
        # "a Dutch woman named Yvonne": come down behind him and tilt up - she stands at the glass, staring in at him
        (8.75, bf + V(0.75, 0.45, 0.32), yf + V(0, 0, -0.60), 30, 'eio'),
        # "saw him for the first time": slow push along her face line to head-and-chest
        (11.6, yf + g * 1.40, yf + V(0, 0, -0.17), 42, 'eio'),
        # "and she fell in love": the push slows right down while her hands come to her chest and the hearts pop
        (12.95, yf2 + g * 1.34, yf2 + V(0, 0, -0.13), 43, 'lin'),
        # "Literally.": on in to her eyes + hearts, still creeping at the end (tight face for the dissolve to B)
        (14.25, yf2 + g * 0.52, yf2 + V(0, 0, -0.022), 60, 'eo'),
        (14.6, yf2 + g * 0.50, yf2 + V(0, 0, -0.02), 61, 'lin'),
    ]


def set_dof(cam, bf, yf, fstop=float(os.environ.get('FSTOP', 4.0))):
    """focus follows what the voice names: the baby, then Yvonne (pulled over 7.9-8.6 s); the hall behind her goes soft"""
    d = cam.data; d.dof.use_dof = True; d.dof.aperture_fstop = fstop
    sc = bpy.context.scene
    for f in range(F0, F1 + 1):
        t = (f - 1) / FPS; w = _sstep(7.9, 8.6, t)
        sc.frame_set(f)
        c = cam.matrix_world.translation
        d.dof.focus_distance = (c - bf).length * (1 - w) + (c - yf).length * w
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


STILL_LIST = [  # (t, what)
    (0.0, 'baby_face_frame0'), (2.0, 'baby_gorilla_pulling_back'), (3.6, 'berlin_zoo_wide'), (5.5, 'bokito'),
    (7.3, 'crane_over_baby'), (8.8, 'yvonne_at_glass'), (10.6, 'push_in_her_face'), (12.75, 'fell_in_love_hands_hearts'), (13.6, 'literally_hearts'),
    (14.3, 'end_tight_face'),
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
    elif mode == 'scan':
        import seg_A_scan
        seg_A_scan.run(R)
    elif mode == 'exec':
        exec(open(argv[1]).read())
    elif mode == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath=argv[1])
    sys.stdout.flush(); os._exit(0)
