"""one_in_six_million_short - who stands where and what they do. Times are VOICE time (sm_words.json), from word anchors.
  the green-eyed woman   GREEN, front (south) edge of the crowd of ~450 in the town square, facing -Y (the sun)
  the big man            MAN, in the plaza crowd (~9,000) north of the square, facing -Y; phone in his left hand
  Jake                   JAKE, at a cafe table in the plaza's sunlit north part, facing -Y; right hand flat on the table
Everyone faces south (-Y): the low sun is behind the camera all the way."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'six_million_short/scripts', REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts',
                REPO + 'mocap', REPO + 'assets/characters/cc_cast']
import om_common as C, mocap, mixseq
import be_scene as BS                       # helpers only (idle pieces, knees, faces); its own anchors are not used

FPS = 24
WORDS = json.load(open(REPO + 'six_million_short/sm_words.json'))


def word(w, n=1):
    k = 0
    for a, b, x in WORDS:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
    raise KeyError((w, n))


def at_syll(chunk_word, n=1):
    return word(chunk_word, n)


AN = dict(green=word('green'), eyes=word('eyes'), brown=word('brown'), hair=word('hair'), one1=word('one', 1),
          fifty=word('fifty'), six1=word('six', 1), tall=word('tall'), one2=word('one', 2), nine=word('nine'),
          thousand=word('thousand'), but=word('but'), subscribed=word('subscribed'), channel=word('channel'),
          one3=word('one', 3), six2=word('six', 2), million=word('million'), lift=word('lift'), ring=word('ring'),
          finger=word('finger'), like=word('like'), this=word('this'), not_=word('not'), human=word('human'))
VOICE_END = WORDS[-1][1]
END = VOICE_END + 1.6                      # the picture keeps moving after the voice ends
LAST = int(round(END * FPS)) + 1


def T(t): return int(round(t * FPS)) + 1


def F_(f): return (f - 1) / FPS


GREEN = (0.0, -4.0)
MAN = [0.0, 70.0]                           # moved to the nearest sunlit spot in sm_build
JAKE = (16.0, 102.0)
TABLE = (JAKE[0] + 0.22, JAKE[1] - 0.45)   # centre of the round table top: in front of his right shoulder (+X), far enough out that his elbow stays clear of his side
TABLE_R, TABLE_TOP = 0.28, 0.92    # a counter-height bistro table: his forearm slopes down to the hand, the sleeve stays off the top
TAP = AN['subscribed'][0] + 0.30            # right index on the button inside "subscribed"; the button turns grey
LIFT = (AN['like'][0] + 0.02, AN['this'][0] + 0.10)   # the ring finger rises during "like this"
STARE = AN['not_'][0] - 0.25                # the people round Jake turn to stare from "you're not"


# ------------------------------------------------------------------ the green-eyed woman (Rocketbox, as in blue_eyes_short)
def green_woman():
    import be_cast, om_fix
    rig, body = be_cast.load_green_woman()
    seq = BS._idle_pieces('idle_standing', END, offset=3.0)
    res = mocap.apply(rig, seq, start_frame=1, at=GREEN, heading=0.0)
    om_fix.dejitter(res, 1.0); BS.fix_knees(res)
    om_fix.ground(rig, res, tol=0.004)
    bl = body[0] if isinstance(body, list) else body
    # relaxed lids through her close-up (no blink while the camera is on her eye), smooth blinks after
    h = 0.085
    lid = [(0.0, 0.16), (1.9, 0.16), (2.2, 0.0)]
    bl_ = [(t, v) for t, v in lid]
    for tb in (2.6, 5.9, 9.4, 12.6, 15.6):
        bl_ += [(tb - h, 0.0), (tb, 1.0), (tb + h, 0.0)]
    bl_.sort()
    BS.rb_face(bl, {'AK_09_EyeBlinkLeft': bl_, 'AK_10_EyeBlinkRight': bl_,
                    'AK_19_EyeSquintLeft': [(t, v * 1.3) for t, v in lid], 'AK_20_EyeSquintRight': [(t, v * 1.3) for t, v in lid]})
    return dict(arm=rig, ms=body if isinstance(body, list) else [body], res=res)


# ------------------------------------------------------------------ the big man (Solo's realistic man) with the phone
def man_face(ms, keys):
    """MPFB expression keys live on the skin AND every face part that follows it (lashes, brows, beard, tear lines):
    key the same name on all of them"""
    for o in ms:
        k = getattr(o.data, 'shape_keys', None)
        if not k: continue
        kb = k.key_blocks
        for name, pts in keys.items():
            if name not in kb: continue
            for t, v in pts: kb[name].value = v; kb[name].keyframe_insert('value', frame=T(t))


def blink_pts(times, peak=1.0, h=0.085, base=0.0):
    pts = [(0.0, base)]
    for tb in times: pts += [(tb - h, base), (tb, peak), (tb + h, base)]
    return pts


def _palm_skin(arm, side, frame, fwd_range=(0.0, 0.2)):
    """om_phone._palm_skin for a rig whose skin is not parented to it (the big man): how far the hand's skin reaches
    out along the palm normal under the phone (hand, finger and metacarpal groups)"""
    import om_phone as P
    h, fwd, across, nrm = P._hand_frame(arm, side); nrm = nrm * P.PALM_SIGN
    sfx = '.L' if side == 'Left' else '.R'; best = 0.0
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in mocap.body_meshes(arm):
        gi = {g.index for g in ob.vertex_groups if (g.name.startswith(f'{side}Hand') and 'Thumb' not in g.name) or
              (g.name.startswith('metacarpal') and g.name.endswith(sfx))}
        if not gi: continue
        mine = {v.index for v in ob.data.vertices if sum(g.weight for g in v.groups if g.group in gi) > 0.5}
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); Mw = ev.matrix_world
        for v in me.vertices:
            if v.index not in mine: continue
            d = Mw @ v.co - h; a = d.dot(fwd); c = d.dot(across)
            if fwd_range[0] < a < fwd_range[1] and abs(c) < P.PW / 2 + 0.01 and abs(d.dot(nrm)) < 0.07:
                best = max(best, d.dot(nrm))
        ev.to_mesh_clear()
    return best


def ground_world(arm, res, root, tol=0.004, every=4):
    """the big man's rig sits under a scaled empty, so om_fix.ground's local fix is off: measure the evaluated skin in
    world space and move the hips (local units) so the lowest point is on the paving every frame"""
    import numpy as np
    scn = bpy.context.scene; meshes = mocap.body_meshes(arm)
    f0, f1 = res.frames; fs = list(range(f0, f1 + 1, every))
    if fs[-1] != f1: fs.append(f1)
    z = []
    for f in fs:
        scn.frame_set(f)
        z.append(mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=3)[:, 2].min())
    z = np.interp(np.arange(f0, f1 + 1), fs, z)
    dz = -mocap.smooth(z - tol, 1.0) / root.scale.z
    res.hips = res.hips + np.stack([0 * dz, 0 * dz, dz], 1)
    mocap.write_action(res.T, res.M, res.hips, f0, res.action.name)
    print('MAN world floor: min/max before', round(float(z.min()), 3), round(float(z.max()), 3))


def _smooth_body(arm, sigma):
    act = arm.animation_data.action; n = 0
    t = np.arange(-4, 5); w = np.exp(-t ** 2 / (2 * sigma ** 2)); w /= w.sum()
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones') or any(k in fc.data_path for k in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky', 'Finger')):
            continue
        kp = fc.keyframe_points
        if len(kp) < 9: continue
        v = np.empty(len(kp) * 2); kp.foreach_get('co', v); v = v.reshape(-1, 2)
        v[:, 1] = np.convolve(np.pad(v[:, 1], 4, mode='edge'), w, mode='valid'); kp.foreach_set('co', v.ravel())
        fc.update(); n += 1
    print('MAN smoothed curves', n, flush=True)


def big_man():
    import sm_man, om_phone as P, om_fix
    P._palm_skin = _palm_skin
    M = sm_man.load(1.96)
    arm = M['arm']
    A = mocap.Sequence(fps=FPS); Lg = mocap.Sequence(fps=FPS)
    tu = TAP - 1.55                                  # the phone comes up 1.55 s before the tap
    A.add('idle_standing', start=2.0, end=2.0 + tu, blend=0.0)
    A.add('look_at_device', start=0.0, end=8.2, blend=0.6, hold=6.0)
    Lg.add('idle_standing', start=2.0, end=2.0 + tu, blend=0.0)
    Lg.add('idle_still', start=1.0, end=9.2, blend=0.6, hold=6.0)
    res = mocap.apply(arm, mixseq.MixSeq(Lg, A, mixseq.UPPER), start_frame=1, at=tuple(MAN), heading=0.0)
    om_fix.dejitter(res, 1.6); BS.fix_knees(res)
    om_fix.ground(arm, res, tol=0.004)
    ground_world(arm, res, M['root'])
    # the phone: portrait, the same shape as Solo's screenshot (1080 x 2340), screen = Solo's channel page
    P.PW, P.PH = 0.074, 0.074 - 0.007 + 0.012 + (0.074 - 0.007) * (2340 / 1080 - 1)
    P.BUTTON_UV = (0.2653, 0.5968)
    phone, scr, mat = P.make_phone('man_phone')
    tex = REPO + 'six_million_short/textures/'
    imgs = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']
    imgs[0].image = bpy.data.images.load(tex + 'sm_phone_before.png', check_existing=True)
    imgs[1].image = bpy.data.images.load(tex + 'sm_phone_after.png', check_existing=True)
    fa = T(TAP - 0.8)
    bpy.context.scene.frame_set(fa)
    P.straighten(arm, 'Left')
    P.attach(arm, phone, fa)
    BS.thumb_hold(arm, P, os.environ.get('THUMB', '35,1,10,20'))
    P.grip(arm, phone, fa)
    P.key_fingers(arm, [1, LAST], 'Left')
    bpy.context.scene.frame_set(fa)
    P.point_pose(arm, 'Right', -P.CURL_SIGN); P.key_fingers(arm, [1, LAST], 'Right')
    tgt, ik = P.index_tap(arm, phone, (T(TAP - 0.5), T(TAP), T(TAP + 0.15), T(TAP + 0.8)))
    P.screen_switch(mat, T(TAP) + 1)
    # phone out of sight until it is in his hand (it is in his hand from the moment the clip lifts it)
    # face: a little more open eyes (the rest lids read sleepy), smooth blinks away from his close moments
    op = [(0.0, 0.25)]
    bl = blink_pts([1.2, 3.3, 7.0, 9.9, 12.8, 15.2], peak=0.75)
    man_face(M['ms'], {'eye-left-opened-up': op, 'eye-right-opened-up': op, 'eye-left-closure': bl, 'eye-right-closure': bl})
    try: _smooth_body(arm, 1.3)          # the scan saw a small hand tremor: a light blur on the body curves (not fingers)
    except Exception as e: print('SMOOTH failed', e, flush=True)
    return dict(arm=arm, ms=M['ms'], res=res, phone=phone, screen=scr, root=M['root'])


# ------------------------------------------------------------------ Jake, the table, the hand
CCB = 'CC_Base_'


def table():
    """a bar-height cafe table: round oak top with a rounded edge, black metal column and round foot (small prop)"""
    import bmesh
    x, y = TABLE
    def mat(name, rgb, rough, metal=0.0, noise=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if noise:
            tc = nt.nodes.new('ShaderNodeTexCoord'); w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'
            w.inputs['Scale'].default_value = 3.0; w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 4.0
            nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
            cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*[c * 0.62 for c in rgb], 1)
            cr.color_ramp.elements[1].color = (*rgb, 1); nt.links.new(w.outputs['Fac'], cr.inputs['Fac'])
            nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
        return m
    wood = mat('table_oak', (0.36, 0.20, 0.09), 0.45, noise=1.0)
    steel = mat('table_steel', (0.03, 0.03, 0.035), 0.35, metal=0.9)
    obs = []
    for nm, r, z0, z1, m, bev in (('table_top', TABLE_R, TABLE_TOP - 0.032, TABLE_TOP, wood, 0.008),
                                  ('table_column', 0.032, 0.03, TABLE_TOP - 0.032, steel, 0.003),
                                  ('table_collar', 0.075, TABLE_TOP - 0.06, TABLE_TOP - 0.032, steel, 0.004),
                                  ('table_foot', 0.24, 0.0, 0.03, steel, 0.008)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2))
        o = bpy.context.object; o.name = nm; o.data.materials.append(m)
        bv = o.modifiers.new('round', 'BEVEL'); bv.width = bev; bv.segments = 4; bv.limit_method = 'ANGLE'
        for p in o.data.polygons: p.use_smooth = True
        o.data.shade_smooth() if hasattr(o.data, 'shade_smooth') else None
        obs.append(o)
    return obs


def _hand_pts(arm, side='R'):
    W = arm.matrix_world; pb = arm.pose.bones
    g = lambda n: W @ pb[f'{CCB}{side}_{n}'].head
    return g('Hand'), g('Mid1'), g('Index1'), g('Pinky1')


def _rot_about(arm, bone, axis, deg):
    W = arm.matrix_world; b = arm.pose.bones[bone]; b.rotation_mode = 'QUATERNION'
    bm = W @ b.matrix; hw = bm.translation
    R = Matrix.Rotation(math.radians(deg), 4, axis)
    b.matrix = W.inverted() @ (Matrix.Translation(hw) @ R @ Matrix.Translation(-hw) @ bm)
    bpy.context.view_layer.update()


def _chain_pts(arm, finger, side='R'):
    W = arm.matrix_world; pb = arm.pose.bones; out = []
    for j in (1, 2):                                   # Jake's cartoon hand has two joints per finger
        b = pb[f'{CCB}{side}_{finger}{j}']; out += [W @ b.head, W @ b.tail]
    return out


SKIN = 0.0085            # finger bone line to the skin under it (Jake's fingers)


def _arm_ik_pole(Tg, M, hips, side, target, pole_dir):
    """mocap.arm_ik with the elbow pointing pole_dir (out to his side and back), not wherever the idle clip had it"""
    P = mocap.target_fk(Tg, M, hips)
    ia, ie, ih = Tg.map[side + 'Arm'], Tg.map[side + 'ForeArm'], Tg.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    pole = (sh + target) / 2 + pole_dir[None] * 0.5
    new_el, new_wr = mocap.two_bone_ik(sh, el, wr, target, pole)
    M = M.copy()
    R1 = mocap.swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh)
    wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = mocap.swing(wr1 - el1, new_wr - el1)
    M[:, ia] = R1 @ M[:, ia]
    M[:, ie] = R2 @ R1 @ M[:, ie]
    return M


def _finger_skin_low(arm, body, finger):
    """lowest evaluated skin point near one right finger (body vertices within 1.6 cm of its bone line)"""
    def seg_d(P, a, b):
        ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
        return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    Mw = np.array(ev.matrix_world); P = P @ Mw[:3, :3].T + Mw[:3, 3]; ev.to_mesh_clear()
    ch = [np.array(p) for p in _chain_pts(arm, finger)]
    tip = ch[-1] - ch[-2]; ch.append(ch[-1] + tip / max(np.linalg.norm(tip), 1e-9) * 0.028)   # the last finger bone stops short of the nail
    d = np.min([seg_d(P, ch[i], ch[i + 1]) for i in range(len(ch) - 1)], axis=0)
    near = P[d < 0.016]
    return float(near[:, 2].min()) if len(near) else 9.0


def _skin_clear(arm, ms, ax, gap=0.0015, fingers=('Index', 'Ring', 'Pinky', 'Thumb')):
    """the real skin (not the bone line) of each right finger: turn whichever joint, whichever way, lifts the lowest
    skin point, one degree at a time, until it is clear of the top"""
    body = [o for o in ms if o.type == 'MESH' and o.name.startswith('CC_Base_Body')][0]
    for finger in fingers:
        low = _finger_skin_low(arm, body, finger); n = 0
        while low < TABLE_TOP + gap and n < 40:
            best = None
            for j in (1, 2):
                for sgn in (-1.0, 1.0):
                    _rot_about(arm, f'{CCB}R_{finger}{j}', ax, sgn)
                    v = _finger_skin_low(arm, body, finger)
                    _rot_about(arm, f'{CCB}R_{finger}{j}', ax, -sgn)
                    if best is None or v > best[0]: best = (v, j, sgn)
            if best[0] <= low + 1e-5: break
            _rot_about(arm, f'{CCB}R_{finger}{best[1]}', ax, best[2]); low = best[0]; n += 1
        print(f'JAKE skin {finger}: lowest {1000 * (low - TABLE_TOP):+.1f} mm after {n} steps', flush=True)


def jake():
    import load_cc, be_cast, om_fix
    _, arm, ms = load_cc.load(REPO + 'assets/characters/cc_cast/jake/source/Jake.fbx', 1.78, (0, 0, 0), name='Jake')
    be_cast.clear_cornea(ms); be_cast.eye_surface(ms)
    BS._under_shirt(ms)
    seq = BS._idle_pieces('idle_still', END, offset=1.0)
    res = mocap.apply(arm, seq, start_frame=1, at=JAKE, heading=0.0)
    om_fix.dejitter(res, 1.2)
    mocap.fix_floor(arm, res, tol=0.008)
    BS.level_head(arm, CCB + 'Head', (JAKE[0], JAKE[1] - 5.0), 'jake')
    Tg = res.T; M0 = res.M.copy()
    fwd_d = Vector((-0.15, -1.0, -0.22)).normalized()         # fingers forward, a little inward, sloping down
    acr = Vector((-1.0, 0.0, 0.0)); acr = (acr - fwd_d * acr.dot(fwd_d)).normalized()   # pinky -> index (thumb side)
    Fd = np.array([list(fwd_d), list(acr), list(fwd_d.cross(acr))]).T

    def place(wz):
        WR = np.array([TABLE[0] - 0.08, TABLE[1] + 0.21, wz])
        tgt = np.repeat(WR[None], len(M0), 0)
        h = Tg.map['RightHand']
        for k in range(4):      # the wrist stays on the same spot every frame while his body sways
            Mm = _arm_ik_pole(Tg, M0, res.hips, 'Right', tgt, np.array([0.85, 0.30, -0.15]))
            P = mocap.target_fk(Tg, Mm, res.hips)
            err = WR[None] - P[:, h]; tgt = tgt + err
        print('JAKE wrist error mm max', round(float(np.abs(err).max()) * 1000, 2), flush=True)
        h, m1, i1, p1 = (Tg.map['RightHand'], Tg.bi[CCB + 'R_Mid1'], Tg.bi[CCB + 'R_Index1'], Tg.bi[CCB + 'R_Pinky1'])
        for f in range(len(Mm)):
            fw = P[f, m1] - P[f, h]; fw /= np.linalg.norm(fw)
            ac = P[f, i1] - P[f, p1]; ac -= fw * ac.dot(fw); ac /= np.linalg.norm(ac)
            Fc = np.stack([fw, ac, np.cross(fw, ac)], 1)
            Mm[f, h] = Fd @ Fc.T @ Mm[f, h]
        res.M = Mm; mocap.write_action(Tg, Mm, res.hips, res.frames[0], res.action.name)
        res.action = arm.animation_data.action

    f0 = T(AN['lift'][0])
    wz = TABLE_TOP + 0.075
    across = fwd_d.cross(Vector((0, 0, 1))).normalized()       # axis: + curls the fingers down (checked below)
    for it in range(3):
        place(wz)
        sc = bpy.context.scene; sc.frame_set(f0)
        act = arm.animation_data.action
        for fc in list(act.fcurves):
            if f'"{CCB}R_' in fc.data_path and any(k in fc.data_path for k in ('Thumb', 'Index', 'Mid', 'Ring', 'Pinky')):
                act.fcurves.remove(fc)
        for f in ('Thumb', 'Index', 'Mid', 'Ring', 'Pinky'):
            for j in (1, 2):
                b = arm.pose.bones[f'{CCB}R_{f}{j}']; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
        # which way is "down" for a curl: try +5 deg on the index and see if its tip goes down
        tip0 = _chain_pts(arm, 'Index')[-1].z
        _rot_about(arm, f'{CCB}R_Index1', across, 5.0); sgn = 1.0 if _chain_pts(arm, 'Index')[-1].z < tip0 else -1.0
        _rot_about(arm, f'{CCB}R_Index1', across, -5.0)
        ax = across * sgn
        # middle finger folded under the palm: knuckle bent down, middle joint bent hard back under
        for j, d in zip((1, 2), (88, 105)): _rot_about(arm, f'{CCB}R_Mid{j}', ax, d)
        body = [o for o in ms if o.type == 'MESH' and o.name.startswith('CC_Base_Body')][0]
        low = _finger_skin_low(arm, body, 'Mid')          # the folded middle finger's real skin rests on the top
        dz = low - (TABLE_TOP + 0.0015)
        print(f'JAKE hand pass {it}: wrist z {wz:.3f}, folded middle lowest {low:.3f} -> move {dz:+.3f}', flush=True)
        if abs(dz) < 0.002: break
        wz -= dz
    # the other fingers bend at each joint (base first) until the next point would go under the skin line on the top
    def settle(finger, axis, steps=(1, 2), maxdeg=85):
        for j in steps:
            ang = 0
            while ang < maxdeg:
                _rot_about(arm, f'{CCB}R_{finger}{j}', axis, 2.0)
                if min(p.z for p in _chain_pts(arm, finger)[2 * (j - 1) + 1:]) < TABLE_TOP + SKIN:
                    _rot_about(arm, f'{CCB}R_{finger}{j}', axis, -2.0); break
                ang += 2
    for f in ('Index', 'Ring', 'Pinky'): settle(f, ax, steps=(1,))
    for f in ('Index', 'Ring', 'Pinky'): settle(f, ax, steps=(2,), maxdeg=30)
    fw_ = (_chain_pts(arm, 'Index')[0] - _hand_pts(arm)[0]).normalized()
    settle('Thumb', fw_ * -sgn, steps=(1,), maxdeg=60); settle('Thumb', ax, steps=(2,), maxdeg=30)
    _skin_clear(arm, ms, ax)
    rep = {f: round(min(p.z for p in _chain_pts(arm, f)) - TABLE_TOP, 4) for f in ('Thumb', 'Index', 'Mid', 'Ring', 'Pinky')}
    print('JAKE finger lowest bone line above the top', rep, flush=True)
    fing = [f'{CCB}R_{f}{j}' for f in ('Thumb', 'Index', 'Mid', 'Ring', 'Pinky') for j in (1, 2)]
    pose = {n: arm.pose.bones[n].rotation_quaternion.copy() for n in fing}
    for n in fing:
        b = arm.pose.bones[n]
        for fr in (1, LAST): b.rotation_quaternion = pose[n]; b.keyframe_insert('rotation_quaternion', frame=fr)
    # the ring finger lifts on "like this": up at the knuckle, straighter at the outer joints, and stays up
    sc = bpy.context.scene; sc.frame_set(T(LIFT[0]))
    for n in fing: arm.pose.bones[n].rotation_quaternion = pose[n]
    bpy.context.view_layer.update()
    for nm in (f'{CCB}R_Ring1', f'{CCB}R_Ring2'):
        arm.pose.bones[nm].keyframe_insert('rotation_quaternion', frame=T(LIFT[0]))
    _rot_about(arm, f'{CCB}R_Ring1', ax, -34.0); _rot_about(arm, f'{CCB}R_Ring2', ax, -10.0)
    for nm in (f'{CCB}R_Ring1', f'{CCB}R_Ring2'):
        for fr in (T(LIFT[1]), LAST): arm.pose.bones[nm].keyframe_insert('rotation_quaternion', frame=fr)
    print('JAKE ring tip up', round(_chain_pts(arm, 'Ring')[-1].z - TABLE_TOP, 3), flush=True)
    for fc in arm.animation_data.action.fcurves:
        if 'Ring' in fc.data_path:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
    # face: neutral, smooth blinks, brows up a touch when everyone stares (he did the impossible)
    bl = BS.blinks([2.0, 5.4, 9.0, 12.2, 14.35])
    br = [(STARE + 0.2, 0.0), (STARE + 0.7, 0.35)]
    BS.cc_face(ms, {'Eye_Blink': bl, 'Brow_Raise_Inner_L': br, 'Brow_Raise_Inner_R': br})
    return dict(arm=arm, ms=ms, res=res)


# ------------------------------------------------------------------ the people round Jake who turn and stare
# headings keep each body within ~60 deg of Jake, so the stare is a real head turn and never an owl twist
NEAR = [('teen', (-1.9, 0.7), 75.0), ('girl', (2.1, 0.5), -80.0), ('teen', (-1.2, 2.1), 85.0), ('girl', (1.3, 2.3), -90.0),
        ('teen', (-3.1, -0.6), 46.0), ('girl', (3.3, -0.9), -55.0), ('teen', (0.2, 3.2), 56.0), ('girl', (-2.9, 2.6), 70.0)]


def near_people(fixed):
    import om_crowd as CR
    CR.MEDIUM = ['idle_standing', 'idle_still', 'shrug_2']
    spots = [(k, (JAKE[0] + dx, JAKE[1] + dy), hd) for k, (dx, dy), hd in NEAR]
    out, placed = CR.lively_near(spots, LAST, fixed=fixed, seed=29)
    look = C.link(bpy.data.objects.new('jake_head_look', None)); look.location = (JAKE[0], JAKE[1], 1.62)
    for arm, ms in out:
        for nm, inf in (('Neck', 0.35), ('Head', 0.85)):
            pb = arm.pose.bones.get(nm) or arm.pose.bones.get('mixamorig:' + nm)
            if pb is None: continue
            c = pb.constraints.new('LOCKED_TRACK'); c.target = look; c.track_axis = 'TRACK_Z'; c.lock_axis = 'LOCK_Y'; c.name = 'stare'
            for t, v in ((STARE, 0.0), (STARE + 0.55, inf)):
                c.influence = v; c.keyframe_insert('influence', frame=T(t))
    return out, placed


# ------------------------------------------------------------------ the 3D numbers (Solo's exception to "no text")
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
YELLOW = (1.0, 0.74, 0.04)


def number(text, at, size, z0, z1, t_in, t_out, cam, name):
    """chunky yellow 3D words with a dark rim (like the Slimey Films logo), turned to the camera; they pop up and rise
    from z0 to z1 at t_in (0.45 s, eased with a small overshoot) and shrink away at t_out (0.3 s)"""
    font = bpy.data.fonts.load(FONT, check_existing=True)
    def mk(nm, off, dz, rgb, emit):
        cu = bpy.data.curves.new(nm, 'FONT'); cu.body = text; cu.font = font; cu.size = size
        cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.10 * size; cu.bevel_depth = 0.018 * size
        cu.bevel_resolution = 3; cu.offset = off
        o = C.link(bpy.data.objects.new(nm, cu)); o.location = (0, 0, dz)
        m = bpy.data.materials.new(nm + '_m'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = 0.35
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
        cu.materials.append(m); o.visible_shadow = False
        return o
    e = C.link(bpy.data.objects.new(name, None))
    front = mk(name + '_front', 0.0, 0.0, YELLOW, 0.55)
    rim = mk(name + '_rim', 0.045 * size, -0.05 * size, (0.10, 0.05, 0.0), 0.0)
    for o in (front, rim): o.parent = e
    c = e.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
    x, y = at
    keys = [(t_in - 0.02, z0, 0.0), (t_in + 0.30, z0 + (z1 - z0) * 0.8, 1.08), (t_in + 0.48, z1, 1.0),
            (t_out, z1 + (z1 - z0) * 0.08, 1.0), (t_out + 0.3, z1 + (z1 - z0) * 0.1, 0.0)]
    for t, z, s in keys:
        e.location = (x, y, z); e.scale = (s, s, s)
        e.keyframe_insert('location', frame=T(t)); e.keyframe_insert('scale', frame=T(t))
    for fc in e.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
    return e
