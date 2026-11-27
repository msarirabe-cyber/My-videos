"""selfie_thieves_short - builds one shot (scene, characters, mocap, props, camera).
usage (inside bpy): import shots; S = shots.build(n)  -> dict with 'f0','f1', ...
Frames are global (frame = t*30 + 1)."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
import lib, sets, rig
import mocap

FPS = 30
# shot: (start s, end s)   cut times from PLAN.txt, confirmed with Whisper (work/words.json)
SHOTS = {1: (0.00, 1.87), 2: (1.87, 3.50), 3: (3.50, 5.81), 4: (5.81, 7.70), 5: (7.70, 9.83),
         6: (9.83, 11.60), 7: (11.60, 13.60), 8: (13.60, 15.10), 9: (15.10, 16.52),
         10: (16.52, 18.38), 11: (18.38, 20.20)}
SELFIE = lib.V + 'tex/selfie.png'            # 4:3 photo (rendered from shot 3)
IPAD_SCREEN = lib.V + 'tex/screen_ipad.png'   # photo letterboxed on the iPad screen
PHONE_SCREEN = lib.V + 'tex/screen_phone.png' # photo letterboxed on a phone screen
SELFIE_AR = 4 / 3          # the selfie photo is landscape 4:3 (iPad held sideways)
FRAME_AR = 9 / 16


def frames(n):
    a, b = SHOTS[n]
    f0 = int(round(a * FPS)) + 1
    f1 = int(round(b * FPS))
    if n == 11:
        f1 = int(round(b * FPS))
    return f0, f1


def eo(t):            # ease-out cubic (owner's fast camera)
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


# ------------------------------------------------------------------ camera
def key_cam(cam, f0, f1, fn):
    """fn(t in 0..1) -> (loc, target, lens, roll_deg); keyed on every frame"""
    for f in range(f0, f1 + 1):
        t = (f - f0) / max(1, f1 - f0)
        loc, tgt, lens, roll = fn(t)
        lib.look(cam, loc, tgt, roll)
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    for fc in cam.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    # euler continuity
    act = cam.animation_data.action
    for i in range(3):
        fc = act.fcurves.find('rotation_euler', index=i)
        pts = fc.keyframe_points
        for k in range(1, len(pts)):
            d = pts[k].co[1] - pts[k - 1].co[1]
            while d > math.pi:
                pts[k].co[1] -= 2 * math.pi
                d = pts[k].co[1] - pts[k - 1].co[1]
            while d < -math.pi:
                pts[k].co[1] += 2 * math.pi
                d = pts[k].co[1] - pts[k - 1].co[1]


def V3(x):
    return Vector(x)


def push(c0, s, frac=0.55, lens=35, roll=0.0, roll1=None, s1=None):
    c0, s = V3(c0), V3(s)
    s1 = V3(s1) if s1 is not None else s

    def fn(t):
        e = eo(t)
        tg = s.lerp(s1, e)
        return tg + (c0 - s) * (1 - frac * e), tg, lens, roll if roll1 is None else roll + (roll1 - roll) * e
    return fn


def pull(c0, s, frac=0.70, lens=35, roll=0.0, s1=None):
    c0, s = V3(c0), V3(s)
    s1 = V3(s1) if s1 is not None else s

    def fn(t):
        e = eo(t)
        tg = s.lerp(s1, e)
        return tg + (c0 - s) * (1 + frac * e), tg, lens, roll
    return fn


def orbit(c0, s, deg=43, lens=35, roll=0.0, dz=0.0, s1=None):
    c0, s = V3(c0), V3(s)
    s1 = V3(s1) if s1 is not None else s

    def fn(t):
        e = eo(t)
        r = Matrix.Rotation(math.radians(deg * e), 3, 'Z')
        tg = s.lerp(s1, e)
        return tg + r @ (c0 - s) + Vector((0, 0, dz * e)), tg, lens, roll
    return fn


def slide(c0, s, d, lens=35, roll=0.0, follow=0.35):
    c0, s, d = V3(c0), V3(s), V3(d)

    def fn(t):
        e = eo(t)
        return c0 + d * e, s + d * e * follow, lens, roll
    return fn


def crane(c0, s, dz, back=0.0, lens=35, roll=0.0, s1=None):
    c0, s = V3(c0), V3(s)
    s1 = V3(s1) if s1 is not None else s

    def fn(t):
        e = eo(t)
        tg = s.lerp(s1, e)
        v = c0 - s
        h = Vector((v.x, v.y, 0))
        return c0 + Vector((0, 0, dz * e)) + h * back * e, tg, lens, roll
    return fn


# ------------------------------------------------------------------ characters
def apply_seq(c, seq, f0, at, heading, floor_z=0.0, plant=True, F=None):
    lib.place_char(c, at[0], at[1], 0)
    res = mocap.apply(c.arm, seq, start_frame=f0, at=at, heading=heading, floor_z=floor_z, plant_feet=plant)
    err = np.array(at) - res.hips[0, :2]
    if np.linalg.norm(err) > 0.005:      # the library's placement drifts with the rig's rest heading
        res.hips[:, :2] += err
        mocap.write_action(res.T, res.M, res.hips, f0, res.action.name)
    if F is not None:
        n = len(res.M)
        if n >= F:
            res.M, res.hips = res.M[:F].copy(), res.hips[:F].copy()
        else:
            res.M = np.concatenate([res.M, np.repeat(res.M[-1:], F - n, 0)])
            res.hips = np.concatenate([res.hips, np.repeat(res.hips[-1:], F - n, 0)])
        res.frames = (f0, f0 + F - 1)
        res.action.fcurves.clear()
        mocap.write_action(res.T, res.M, res.hips, f0, res.action.name)
    return res


def apply_seq_end(c, seq, f0, end_at, heading, floor_z=0.0, F=None):
    """like apply_seq but places the character so the hips END at end_at"""
    r = apply_seq(c, seq, f0, (0.0, 0.0), heading, floor_z, True, F)
    d = r.hips[-1, :2] - r.hips[0, :2]
    at = (end_at[0] - d[0], end_at[1] - d[1])
    return apply_seq(c, seq, f0, at, heading, floor_z, True, F)


def seat_fix(res, c, seat_top, frame_local):
    """lift/lower the hips so the buttocks rest ON seat_top (z); feet stay where they were"""
    T = res.T
    P = target_fk(res)
    feet = {s: P[:, T.map[s + 'Foot']].copy() for s in ('Left', 'Right')}
    mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
    bpy.context.scene.frame_set(res.frames[0] + frame_local)
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for o in c.meshes:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        names = {g.index: g.name for g in o.vertex_groups}
        mw = e.matrix_world
        hz = P[frame_local, T.map['Hips'], 2]
        for v in me.vertices:
            if not v.groups:
                continue
            g = max(v.groups, key=lambda g: g.weight)
            nm = names.get(g.group, '')
            if 'Hips' in nm or 'UpLeg' in nm:
                w = mw @ v.co
                if w.z < hz + 0.02:
                    zs.append(w.z)
        e.to_mesh_clear()
    dz = seat_top - min(zs)
    res.hips[:, 2] += dz
    P = target_fk(res)
    for s in ('Left', 'Right'):
        res.M = mocap.leg_ik(T, res.M, res.hips, s, feet[s], P)
        P = target_fk(res)
    return dz


def target_fk(res):
    return mocap.target_fk(res.T, res.M, res.hips)


def J(res, canon):
    return target_fk(res)[:, res.T.map[canon]]


def ipad_matrix(ctr, screen_n, long_axis):
    """iPad local: X short side, Y long side, Z screen normal"""
    z = Vector(screen_n).normalized()
    y = Vector(long_axis)
    y = (y - z * y.dot(z)).normalized()
    x = y.cross(z)
    m = Matrix.Identity(4)
    m.col[0][:3] = x
    m.col[1][:3] = y
    m.col[2][:3] = z
    m.translation = Vector(ctr)
    return m


def key_matrix(o, f, m):
    o.matrix_world = m
    o.keyframe_insert('location', frame=f)
    o.rotation_mode = 'QUATERNION'
    o.keyframe_insert('rotation_quaternion', frame=f)


def rim_light(loc, target, energy=300, color=(0.7, 0.8, 1.0), size=1.0):
    return lib.area('Rim', loc, target, energy, color, size)


GRIP_TABLET = {'Index': (80, 12, 4), 'Middle': (82, 12, 4), 'Ring': (84, 12, 4), 'Pinky': (86, 12, 4), 'Thumb': (0, 5, 5)}
RELAX = {'Index': (15, 20, 10), 'Middle': (18, 24, 12), 'Ring': (22, 26, 12), 'Pinky': (26, 28, 14), 'Thumb': (5, 10, 8)}


def tablet_grip(res, M_ipad, w):
    """both hands on the iPad's short sides (landscape): palms on the edges,
    four fingers flat on the back, thumbs on the front bezel.
    M_ipad: list of per-frame 4x4 world matrices (numpy) of the iPad"""
    F = len(res.M)
    Mi = np.array([np.array(m) for m in M_ipad])
    ctr = Mi[:, :3, 3]
    X, Y, Z = Mi[:, :3, 0], Mi[:, :3, 1], Mi[:, :3, 2]
    errs = []
    # which end is on the character's left? character's left = +X world when facing -Y;
    # use the hips-side axis
    P = target_fk(res)
    T = res.T
    lv = P[:, T.map['LeftArm']] - P[:, T.map['RightArm']]
    sgn = np.sign((lv * Y).sum(-1))[:, None]          # +1 if +Y end is on his left
    for side, s in (('Left', 1), ('Right', -1)):
        endv = Y * sgn * s
        pp = ctr + endv * 0.1225
        n = -endv                                     # palm toward the iPad centre
        d = -Z + X * 0.0 + np.cross(Z, endv) * 0.0
        # fingers pointing behind the iPad, slightly upward along the short axis
        up = X * np.sign((X[:, 2]))[:, None]
        d = -Z + up * 0.30
        errs.append(rig.grip(res, side, pp - Z * 0.004 + up * 0.01, n, d, w, 0.010))
        rig.curl(res, side, GRIP_TABLET, w)
        thumb_t = ctr + endv * 0.117 + Z * 0.006 + up * 0.030
        rig.aim_finger(res, side, 'Thumb', thumb_t, w)
    return errs


def hand_on(res, side, pt, n, d, w, fingers=None, thick=0.012):
    e = rig.grip(res, side, pt, n, d, w, thick)
    if fingers:
        rig.curl(res, side, fingers, w)
    return e


# ------------------------------------------------------------------ street shots
THIEF1_SEL = (-3.45, 0.95)     # selfie spot on the sidewalk, under the street light
THIEF2_SEL = (-3.10, 1.10)


def street_base(n):
    scn = lib.reset()
    lib.render_setup()
    S = sets.build_street()
    f0, f1 = frames(n)
    scn.frame_start, scn.frame_end = f0, f1
    S['f0'], S['f1'] = f0, f1
    S['scn'] = scn
    return S


def thieves(S, styled=True):
    t1 = lib.load_cool_man('Thief1')
    t2 = lib.load_fool('Thief2', 1.86)
    lib.restyle_fool(t2)
    capo = lib.cap('RedCap')
    fit_cap_rest(t2, capo)
    S['t1'], S['t2'], S['cap'] = t1, t2, capo
    return t1, t2


def fit_cap_rest(t2, capo, scale=1.2):
    """in the rest pose: cap rim just above the (big) eyes, hair that would poke through removed,
    then parented to the Head bone"""
    import bmesh
    bpy.context.view_layer.update()
    eyes = [o for o in t2.objs if o.name.startswith('Sphere') and o.name != 'Sphere.002' and o.type == 'MESH']
    lo, hi = lib.bb_bounds(eyes)
    arm = t2.arm
    hb = [b for b in arm.pose.bones if b.name == 'Head'][0]
    hm = arm.matrix_world @ hb.matrix
    rim = hi[2] + 0.022
    m = Matrix.Translation(Vector((hm.translation.x, hm.translation.y + 0.012, rim))) @ Matrix.Scale(scale, 4)
    capo.matrix_world = m
    # delete hair faces above the rim (they are inside the cap)
    body = [o for o in t2.meshes if o.name.startswith('LP')][0]
    mw = body.matrix_world
    bm = bmesh.new()
    bm.from_mesh(body.data)
    hair_i = [i for i, mt in enumerate(body.data.materials) if mt and mt.name.startswith('fool_hair')]
    kill = [f for f in bm.faces if f.material_index in hair_i and (mw @ f.calc_center_median()).z > rim + 0.004]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(body.data)
    bm.free()
    lib.attach_to_bone(capo, arm, 'Head')


def fit_cap(S, res2):
    return
    """red cap on thief 2's head, parented to the Head bone"""
    t2 = S['t2']
    capo = S['cap']
    T = res2.T
    bpy.context.scene.frame_set(res2.frames[0])
    bpy.context.view_layer.update()
    pb = t2.arm.pose.bones[T.bnames[T.map['Head']]]
    hm = t2.arm.matrix_world @ pb.matrix
    # head top from mesh: highest vertex
    lo, hi = lib.mesh_bounds(t2.meshes)
    head = hm.translation
    up = (hm.to_3x3() @ Vector((0, 1, 0))).normalized()     # bone Y = up the head
    fwd = Vector((0, -1, 0))
    m = Matrix.Identity(4)
    # cap local: Z up, -Y forward (brim)
    zc = up
    yc = -(fwd - zc * fwd.dot(zc)).normalized()
    xc = yc.cross(zc)
    m.col[0][:3] = xc
    m.col[1][:3] = yc
    m.col[2][:3] = zc
    s = getattr(t2, 'cap_scale', 1.18)
    m.translation = Vector((head.x, head.y + 0.005, hi[2] - 0.072 * s))
    capo.matrix_world = m @ Matrix.Scale(s, 4)
    lib.attach_to_bone(capo, t2.arm, pb.name)


def s_light_and_world_street(S, flash=False):
    pass


# --- shot 1: low push-in, thieves sneak to the car, thief 1 pulls the door open
def shot1():
    S = street_base(1)
    f0, f1 = S['f0'], S['f1']
    F = f1 - f0 + 1
    t1, t2 = thieves(S)
    hinge = S['hinge']
    handle = S['handle']
    # door: closed until 0.80 s, swings to 62 deg by 1.45 s (eased)
    for f in range(f0, f1 + 1):
        t = (f - f0) / FPS
        a = rig.ease((t - 0.80) / 0.65) * 62
        hinge.rotation_euler.z = math.radians(-a) if False else math.radians(a)
        hinge.keyframe_insert('rotation_euler', index=2, frame=f)
    # thieves: sneak in diagonally across the sidewalk, stop at the door
    seq1 = mocap.Sequence().add('walk_sneaky_2', start=4.3, end=5.5, speed=1.5).add('idle_still', start=1.0, end=4.0, blend=0.45)
    r1 = apply_seq_end(t1, seq1, f0, (0.40, 0.60), heading=-42, floor_z=0.15, F=F)
    seq2 = mocap.Sequence().add('walk_sneaky_2', start=5.0, end=6.4, speed=1.5).add('idle_still', start=3.0, end=6.0, blend=0.45)
    r2 = apply_seq_end(t2, seq2, f0, (1.02, 0.95), heading=-58, floor_z=0.15, F=F)
    fit_cap(S, r2)
    # handle path (world) per frame
    hp = []
    for f in range(f0, f0 + F):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        hp.append(np.array(handle.matrix_world.translation))
    hp = np.array(hp)
    hn = []        # door outward normal per frame (rotate +Y by hinge angle)
    for f in range(f0, f0 + F):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        hn.append(np.array(hinge.matrix_world.to_3x3() @ Vector((0, 1, 0))))
    hn = np.array(hn)
    # right hand: reach 0.45-0.78 s, hold while the door swings to ~35 deg (1.12 s), let go by 1.35 s
    w = rig.ramp(F, 0.45 * FPS, 0.78 * FPS, 1.10 * FPS, 1.40 * FPS)
    # four fingers under the handle (palm up-ish, facing the door), thumb resting on the door
    pt = hp + hn * 0.035 + np.array([0, 0, -0.025])
    n = -hn * 0.6 + np.array([0, 0, 1.0]) * 0.8
    d = np.cross(hn, np.array([0, 0, 1.0]))
    d = -d       # fingers point toward the hinge side... wrap under
    hand_on(r1, 'Right', pt, n, d, w, {'Index': (55, 55, 25), 'Middle': (58, 55, 25), 'Ring': (60, 55, 25), 'Pinky': (62, 55, 25), 'Thumb': (5, 5, 5)})
    rig.look_at(r1, hp, rig.ramp(F, 0.2 * FPS, 0.5 * FPS), 50)
    rig.look_at(r2, np.tile(np.array([-6.0, -4.0, 1.3]), (F, 1)), rig.ramp(F, 0.6 * FPS, 1.1 * FPS), 55)
    rig.smooth_M(r1, 1.0)
    rig.commit(r1)
    rig.commit(r2)
    S['r1'], S['r2'] = r1, r2
    # camera: low angle from the lawn, push-in 55% on the thieves + door
    cam = lib.camera(lens=24)
    subj = (0.15, 0.55, 0.95)
    subj = (0.45, 0.62, 1.0)
    key_cam(cam, f0, f1, push((-3.05, 4.55, 0.42), subj, 0.55, 24, 6, 3, s1=(0.15, 0.45, 0.95)))
    S['cam'] = cam
    # rim lights: cool from behind (street side), warm key from the street light
    lib.area('RimBlue', (-1.5, -4.0, 2.6), (0.4, 0.8, 1.2), 900, (0.55, 0.68, 1.0), 2.0)
    lib.area('Fill', (-2.2, 3.0, 2.2), (0.5, 0.7, 1.2), 260, (1.0, 0.78, 0.55), 2.5)
    return S


# --- shot 2: from the passenger footwell, pull-back: the iPad on the seat, hands lift it out
def shot2():
    S = street_base(2)
    f0, f1 = S['f0'], S['f1']
    F = f1 - f0 + 1
    t1, t2 = thieves(S)
    S['hinge'].rotation_euler.z = math.radians(62)
    # thief 2 waits behind on the sidewalk (only his legs may show) - hide for speed
    for o in t2.objs + [S['cap']]:
        o.hide_render = True
    ip = lib.ipad(None)          # screen dark while lying on the seat
    S['ipad'] = ip
    seat = S['seat']
    # iPad on the passenger seat cushion
    p0 = Vector(seat) + Vector((0.05, 0.0, 0.004))
    m_seat = ipad_matrix(p0, (0, 0, 1), (1, 0, 0))
    seq = mocap.Sequence().add('pick_up_box', start=1.95, end=3.05, speed=0.85)
    r1 = apply_seq(t1, seq, f0, at=(-0.25, 0.42), heading=0, floor_z=0.15, F=F)
    # iPad path: on seat until 0.55 s, lifted 0.55-1.4 s up and out through the door
    mats = []
    for i in range(F):
        t = i / FPS
        k = rig.ease((t - 0.55) / 0.85)
        pos = p0.lerp(Vector((p0.x + 0.05, 0.35, 1.05)), k)
        pos.z += math.sin(k * math.pi) * 0.10
        tilt = Vector((0, 0, 1)).lerp(Vector((0, 0.85, 0.55)), k)
        m = ipad_matrix(pos, tilt, (1, 0, 0))
        mats.append(m)
        key_matrix(ip, f0 + i, m)
    w = rig.ramp(F, 0.15 * FPS, 0.50 * FPS)
    tablet_grip(r1, mats, w)
    rig.look_at(r1, np.array([np.array(m.translation) for m in mats]), np.ones(F), 70)
    rig.smooth_M(r1, 1.0)
    rig.commit(r1)
    S['r1'] = r1
    cam = lib.camera(lens=20)
    A, B = Vector((-0.64, -0.60, 0.70)), Vector((-0.72, -1.00, 0.76))
    pos = [np.array(m.translation) for m in mats]

    def fn(t):
        e = eo(t)
        i = min(F - 1, int(round(t * (F - 1))))
        tg = Vector(p0).lerp(Vector(pos[i]), 0.7)
        return A.lerp(B, e), tg, 18, 4
    key_cam(cam, f0, f1, fn)
    S['cam'] = cam
    lib.area('DomeLight', (0.0, -0.5, 1.6), (0, -0.5, 0), 25, (0.6, 0.7, 1.0), 0.6)
    lib.area('StreetSpill', (-0.4, 1.8, 2.2), (-0.3, -0.4, 0.6), 220, (1.0, 0.75, 0.45), 1.0)
    return S


# --- shots 3 + 4: the selfie under the street light, then the macro push into the screen
UP_LOCAL = 0.95          # s into shot 3 when the iPad is fully raised
FLASH_F = 160            # global frame of the photo flash (word "camera" 5.24-5.54 s)


def selfie_scene(n):
    """thieves on the sidewalk under the street light; thief 1 raises the iPad at arm's
    length (landscape), thief 2 squeezes in with his arm around thief 1's shoulders"""
    S = street_base(n)
    f0, f1 = S['f0'], S['f1']
    F = f1 - f0 + 1
    t1, t2 = thieves(S)
    S['hinge'].rotation_euler.z = math.radians(62)
    s3a, _ = frames(3)
    off = f0 - s3a                    # shot-3-local frame of our first frame
    # mocap: calm standing idle (the same clip continues from shot 3 into shot 4)
    seq1 = mocap.Sequence().add('idle_standing', start=0.0, end=3.85, speed=0.9)
    seq2 = mocap.Sequence().add('idle_standing', start=0.2, end=3.9, speed=0.9)
    r1 = apply_seq(t1, seq1, s3a, THIEF1_SEL, 0, 0.15, F=F + off)
    r2 = apply_seq(t2, seq2, s3a, (THIEF2_SEL[0] + 0.08, THIEF2_SEL[1]), 0, 0.15, F=F + off)
    Ft = F + off
    P1 = target_fk(r1)
    T1 = r1.T
    eyes = (P1[:, T1.map['Head']] + np.array([0.12, -0.05, 0.08]))     # between the two faces
    # iPad: from chest height to arm's length up (landscape, screen toward their faces)
    ip = lib.ipad(IPAD_SCREEN)
    S['ipad'] = ip
    lo_ctr = P1[0, T1.map['Spine2']] + np.array([0.10, -0.36, 0.02])
    hi_ctr = np.array([THIEF1_SEL[0] + 0.22, THIEF1_SEL[1] - 0.47, P1[0, T1.map['Head'], 2] + 0.20])
    mats = []
    for i in range(Ft):
        k = rig.ease((i / FPS - 0.15) / (UP_LOCAL - 0.15))
        ctr = Vector(lo_ctr).lerp(Vector(hi_ctr), k)
        face = Vector(eyes[min(i, Ft - 1)]) * 0 + Vector((THIEF1_SEL[0] + 0.21, THIEF1_SEL[1] + 0.05, P1[0, T1.map['Head'], 2] + 0.05))
        sn = (face - ctr).normalized()
        sn_lo = Vector((0, 0.55, 0.85)).normalized()
        sn = sn_lo.lerp(sn, k).normalized()
        mats.append(ipad_matrix(ctr, sn, (1, 0, 0)))
    for i in range(off, Ft):
        key_matrix(ip, s3a + i, mats[i])
    w = np.ones(Ft)
    tablet_grip(r1, mats, w)
    rig.look_at(r1, np.array([np.array(m.translation) for m in mats]), np.ones(Ft), 50)
    # thief 2: lean in (squeeze) 0.25-0.9 s, right arm around thief 1's shoulders
    wl = rig.ramp(Ft, 0.25 * FPS, 0.90 * FPS)
    rig.turn_bone(r2, 'Neck', (0, -1, 0), 6, wl)
    P1 = target_fk(r1)
    sh = P1[:, T1.map['RightArm']] + np.array([0.03, 0.02, 0.085])
    wa = rig.ramp(Ft, 0.30 * FPS, 0.95 * FPS)
    # first swing the arm up behind thief 1's neck (sets the elbow behind him), then onto the far shoulder
    mid = P1[:, T1.map['Neck']] + np.array([0.0, 0.22, 0.02])
    hand_on(r2, 'Right', mid, np.tile([0, 0.15, -1.0], (Ft, 1)), np.tile([-1.0, -0.2, 0.0], (Ft, 1)), wa, None, 0.03)
    hand_on(r2, 'Right', sh, np.tile([0, 0.15, -1.0], (Ft, 1)), np.tile([-0.35, -0.75, -0.55], (Ft, 1)), wa, None, 0.03)
    rig.look_at(r2, np.array([np.array(m.translation) for m in mats]), rig.ramp(Ft, 0.2 * FPS, 0.8 * FPS), 50)
    rig.smooth_M(r1, 1.0)
    rig.smooth_M(r2, 1.0)
    for r in (r1, r2):
        r.M, r.hips = r.M[off:], r.hips[off:]
        r.frames = (f0, f1)
        rig.commit(r)
    fit_cap(S, r2)
    S['r1'], S['r2'], S['mats'] = r1, r2, mats[off:]
    # lights: the street light is the key (above-front); cool rim from behind; soft warm fill
    lib.area('RimBlue', (-1.2, 3.8, 2.8), (-1.7, 1.0, 1.4), 700, (0.55, 0.68, 1.0), 2.0)
    lib.area('Fill', (-1.4, -2.6, 1.6), (-1.7, 1.0, 1.4), 160, (1.0, 0.8, 0.6), 3.0)
    # photo flash from the iPad (soft white), global frames FLASH_F..+3
    fl = lib.area('Flash', (0, 0, 0), (0, 1, 0), 0, (1.0, 0.98, 0.95), 0.25)
    m = mats[min(len(mats) - 1, max(0, FLASH_F - f0))] if f0 <= FLASH_F <= f1 else mats[-1]
    fl.matrix_world = Matrix(m) @ Matrix.Translation((0, 0, 0.05))
    fl.rotation_mode = 'QUATERNION'
    fl.rotation_quaternion = (Matrix(m).to_3x3() @ Matrix.Rotation(math.pi, 3, 'X')).to_quaternion()
    for f, e in ((FLASH_F - 1, 0), (FLASH_F, 14), (FLASH_F + 1, 11), (FLASH_F + 2, 5), (FLASH_F + 3, 0)):
        fl.data.energy = e
        fl.data.keyframe_insert('energy', frame=f)
    return S


def shot3():
    S = selfie_scene(3)
    f0, f1 = S['f0'], S['f1']
    cam = lib.camera(lens=30)
    s = (THIEF1_SEL[0] + 0.22, THIEF1_SEL[1] - 0.15, 1.50)
    key_cam(cam, f0, f1, orbit((s[0] - 0.65, s[1] - 1.75, 1.15), s, 43, 32, 0, 0.10))
    S['cam'] = cam
    return S


def selfie_camera(S, frame=FLASH_F):
    """the iPad's front camera (landscape: centre of the top long edge)"""
    m = S['mats'][frame - S['f0']]
    m = Matrix(m)
    up = m.to_3x3() @ Vector((1, 0, 0))
    if up.z < 0:
        up = -up
    pos = m.translation + up * 0.075 + m.to_3x3() @ Vector((0, 0, 0.06))   # just in front of his thumbs
    cam = lib.camera('SelfieCam', 18)
    sn = m.to_3x3() @ Vector((0, 0, 1))
    cam.location = pos
    cam.rotation_mode = 'QUATERNION'
    # camera -Z along the screen normal, camera +Y = up
    z = -sn
    x = up.cross(sn).normalized() * -1
    y = sn.cross(x).normalized() * -1
    R = Matrix((x, y, -z)).transposed() if False else None
    cam.rotation_quaternion = sn.to_track_quat('-Z', 'Y')
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.sensor_width = 36
    cam.data.lens = 18 / math.tan(math.radians(104 / 2))
    return cam


def shot4():
    S = selfie_scene(4)
    f0, f1 = S['f0'], S['f1']
    ip = S['ipad']
    m = Matrix(S['mats'][-1])
    R = m.to_3x3()
    ctr = m.translation
    sn = R @ Vector((0, 0, 1))
    ylong = R @ Vector((0, 1, 0))
    xs = R @ Vector((1, 0, 0))
    up = xs if xs.z > 0 else -xs
    # screen image rect: screen plane w=0.155 (short, X) h=0.225 (long, Y); landscape view:
    # the 4:3 photo fills the screen height (0.155) -> photo width 0.2067
    ph_h = 0.175 - 2 * 0.010
    end_h = ph_h                         # 9:16 frame filled by the centre of the photo
    scr = ctr + sn * (0.006 / 2 + 0.0006)
    d_end = end_h / 2 / math.tan(math.atan(18 / 35))      # placeholder, fixed below
    cam = lib.camera(lens=35)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.sensor_height = 36
    lens = 50.0
    d_end = (end_h / 2) * lens / 18.0
    c_end = scr + sn * d_end
    c_start = scr + sn * 0.40 + up * 0.16 - ylong * 0.18
    def fn(t):
        e = eo(t)
        c = c_start.lerp(c_end, e)
        tg = scr + (up * 0.02) * (1 - e)
        return c, tg, lens, 0.0
    # roll so the photo is upright: camera up = 'up'
    key_cam(cam, f0, f1, fn)
    # exact last frames: perpendicular, photo-up = camera up
    for f in range(f1 - 1, f1 + 1):
        cam.location = c_end
        cam.rotation_mode = 'XYZ'
        q = (-sn).to_track_quat('-Z', 'Y')
        cam.rotation_euler = q.to_euler('XYZ', cam.rotation_euler)
    for o in S['t1'].meshes:
        o.visible_camera = True
        o.keyframe_insert('visible_camera', frame=200)
        o.visible_camera = False
        o.keyframe_insert('visible_camera', frame=201)
    S['cam'] = cam
    S['end_cam'] = (c_end, sn, up, end_h)
    return S


# ------------------------------------------------------------------ owner's home (shots 5-7)
OWNER_AT = (-0.60, 1.10)
PH_W, PH_H = 0.072, 0.150
SCR_W, SCR_H = PH_W - 2 * 0.0035, PH_H - 2 * 0.0035
PHOTO_H_PHONE = SCR_W * 3 / 4                   # photo height on the phone screen
TAP_F = 358                                      # thumb taps "post" (word 'posts' 11.60-11.80 s)
PHONE_HOLD = {'Index': (35, 55, 30), 'Middle': (38, 55, 30), 'Ring': (42, 55, 30), 'Pinky': (55, 60, 30), 'Thumb': (5, 10, 5)}


def phone_frames(res, dist=0.28, drop=0.30, side=0.04, tilt_to='face'):
    """per-frame phone matrices in front of the chest, screen toward the face (portrait)"""
    P = target_fk(res)
    T = res.T
    F = len(P)
    head = P[:, T.map['Head']]
    chest = P[:, T.map['Spine2']]
    l, r = P[:, T.map['LeftArm']], P[:, T.map['RightArm']]
    right = r - l
    right[:, 2] = 0
    right /= np.linalg.norm(right, axis=1, keepdims=True)
    fwd = -np.cross(right, [0, 0, 1.0])
    # forward = away from the backrest: use the head->nose direction of the rest heading
    face = head + np.array([0, 0, 0.07])
    ctr = chest + fwd * dist + right * side
    ctr[:, 2] = chest[:, 2] + 0.02
    mats = []
    for f in range(F):
        sn = Vector(face[f] - ctr[f]).normalized()
        upv = Vector((0, 0, 1)) - sn * sn.z
        m = Matrix.Identity(4)
        z = sn
        y = upv.normalized()
        x = y.cross(z)
        m.col[0][:3] = x
        m.col[1][:3] = y
        m.col[2][:3] = z
        m.translation = Vector(ctr[f])
        mats.append(m)
    return mats, fwd, right


def phone_grip_right(res, mats, w, thumb_target=None, thumb_w=None):
    """pose B: right hand, four fingers on the back, pinky under the bottom, thumb on the screen side"""
    Mi = np.array([np.array(m) for m in mats])
    ctr, X, Y, Z = Mi[:, :3, 3], Mi[:, :3, 0], Mi[:, :3, 1], Mi[:, :3, 2]
    # palm behind the phone's lower-right, facing the phone back
    pp = ctr - Z * (0.004 + 0.002) + X * 0.018 - Y * 0.035
    n = Z.copy()
    d = -X * 0.85 + Y * 0.45
    e = rig.grip(res, 'Right', pp, n, d, w, 0.012)
    rig.curl(res, 'Right', PHONE_HOLD, w)
    # thumb rests over the screen's right edge (1 cm above the glass) or taps the target
    rest = ctr + X * 0.037 - Y * 0.01 + Z * 0.004
    tgt = rest if thumb_target is None else rest * (1 - thumb_w[:, None]) + thumb_target * thumb_w[:, None]
    rig.aim_finger(res, 'Right', 'Thumb', tgt, w)
    return e


def thigh_rest(res, side, w):
    P = target_fk(res)
    T = res.T
    hp, kn = P[:, T.map[side + 'UpLeg']], P[:, T.map[side + 'Leg']]
    pt = hp + (kn - hp) * 0.62 + np.array([0, 0, 0.075])
    d = kn - hp
    d[:, 2] = 0
    rig.grip(res, side, pt, np.tile([0, 0, -1.0], (len(P), 1)), d, w, 0.012)
    rig.curl(res, side, RELAX, w)


def owner_scene(n):
    scn = lib.reset()
    lib.render_setup()
    A = sets.build_apartment()
    f0, f1 = frames(n)
    scn.frame_start, scn.frame_end = f0, f1
    F = f1 - f0 + 1
    s5, _ = frames(5)
    off = f0 - s5
    Ft = F + off
    ow = lib.load_dancer('Owner')
    lib.restyle_dancer(ow)
    seq = mocap.Sequence().add('get_up_from_chair', start=0.0, end=2.0, speed=0.35)
    r = apply_seq(ow, seq, s5, OWNER_AT, 0, 0.0, F=Ft)
    hit = sets.raycast_down(A['meshes'], OWNER_AT[0], OWNER_AT[1] - 0.05)
    seat_top = hit[0].z if hit else 0.45
    dz = seat_fix(r, ow, seat_top, 0)
    # she leans in toward the photos in shot 6 (9.95-10.6 s), surprise jolt at 10.36 ("sees")
    wl = rig.ramp(Ft, (10.0 - 7.70) * FPS, (10.6 - 7.70) * FPS)
    rig.turn_bone(r, 'Spine1', (1, 0, 0), -9, wl)
    jolt = rig.ramp(Ft, (10.30 - 7.70) * FPS, (10.42 - 7.70) * FPS, (10.50 - 7.70) * FPS, (10.9 - 7.70) * FPS)
    rig.turn_bone(r, 'Neck', (1, 0, 0), 10, jolt)
    mats, fwd, right = phone_frames(r)
    ph = lib.phone('OwnerPhone', PHONE_SCREEN)
    for i in range(off, Ft):
        key_matrix(ph, s5 + i, mats[i])
    w = np.ones(Ft)
    # thumb tap in shot 7
    Mi = np.array([np.array(m) for m in mats])
    tap_pt = Mi[:, :3, 3] + Mi[:, :3, 2] * (0.004 + 0.0006 + 0.006) + Mi[:, :3, 0] * 0.004 - Mi[:, :3, 1] * 0.004
    tf = TAP_F - s5
    tw = rig.ramp(Ft, tf - 6, tf, tf + 3, tf + 10)
    phone_grip_right(r, mats, w, tap_pt, tw)
    thigh_rest(r, 'Left', w)
    rig.look_at(r, Mi[:, :3, 3], np.ones(Ft), 60)
    rig.smooth_M(r, 1.0)
    r.M, r.hips = r.M[off:], r.hips[off:]
    r.frames = (f0, f1)
    rig.commit(r)
    S = {'f0': f0, 'f1': f1, 'scn': scn, 'owner': ow, 'r': r, 'phone': ph, 'mats': mats[off:], 'A': A, 'seat': seat_top}
    lib.area('KeyFace', (OWNER_AT[0] + 0.9, OWNER_AT[1] - 1.3, 1.7), (OWNER_AT[0], OWNER_AT[1], 1.1), 90, (1.0, 0.85, 0.7), 1.2)
    lib.area('Rim', (OWNER_AT[0] - 1.0, OWNER_AT[1] + 0.9, 1.9), (OWNER_AT[0], OWNER_AT[1], 1.1), 120, (0.75, 0.8, 1.0), 0.8)
    return S


def phone_window_cam(cam, m, lens=35.0):
    """camera pose that exactly fills the 9:16 frame with the centre of the photo on a phone"""
    m = Matrix(m)
    R = m.to_3x3()
    sn = R @ Vector((0, 0, 1))
    up = R @ Vector((0, 1, 0))
    scr = m.translation + sn * (0.008 / 2 + 0.0006)
    d = (PHOTO_H_PHONE / 2) * lens / 18.0
    return scr + sn * d, scr, sn, up


def cam_pose(cam, loc, fwd, up, lens, f):
    cam.location = loc
    cam.rotation_mode = 'XYZ'
    z = -fwd.normalized()
    x = up.cross(z).normalized()
    y = z.cross(x)
    R = Matrix((x, y, z)).transposed()
    cam.rotation_euler = R.to_euler('XYZ', cam.rotation_euler)
    cam.data.lens = lens
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_euler', frame=f)
    cam.data.keyframe_insert('lens', frame=f)


def shot5():
    S = owner_scene(5)
    f0, f1 = S['f0'], S['f1']
    cam = lib.camera(lens=35)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.sensor_height = 36
    head = J(S['r'], 'Head')
    F = f1 - f0 + 1
    for i in range(F):
        t = i / (F - 1)
        e = eo(t)
        loc0, scr, sn, up = phone_window_cam(cam, S['mats'][i])
        d0 = (loc0 - scr).length
        # distance grows exponentially (fast pull), direction swings from the screen normal
        # to the front-right of her (clear of her head)
        d = d0 * (1.25 / d0) ** (e ** 1.3)
        endv = Vector((-0.25, -0.50, 0.83)).normalized()
        dirv = sn.slerp(endv, min(1.0, eo(min(1, t * 7.0))))
        loc = scr + dirv.normalized() * d
        focus = scr.lerp(Vector(head[i]) + Vector((0, 0, -0.28)), eo(min(1.0, max(0.0, (t - 0.12) / 0.6))))
        upv = up.lerp(Vector((0, 0, 1)), e).normalized()
        cam_pose(cam, loc, focus - loc, upv, 35.0, f0 + i)
    S['cam'] = cam
    return S


def shot6():
    S = owner_scene(6)
    f0, f1 = S['f0'], S['f1']
    cam = lib.camera(lens=45)
    s = (OWNER_AT[0], OWNER_AT[1] - 0.25, 1.05)
    key_cam(cam, f0, f1, crane((OWNER_AT[0] + 0.25, OWNER_AT[1] - 1.55, 1.35), s, -0.28, 0.0, 45, 0, s1=(OWNER_AT[0], OWNER_AT[1] - 0.25, 1.0)))
    S['cam'] = cam
    return S


def shot7():
    S = owner_scene(7)
    f0, f1 = S['f0'], S['f1']
    ph = S['phone']
    # grid of the same selfie spreading over the screen after the tap
    gm = lib.screen_mat('GridTile', SELFIE, 1.0)
    black = lib.mat('ScrBlack', (0.0, 0.0, 0.0), 0.3)
    bl = lib.screen_plane('ScrCover', SCR_W, SCR_H, lib.screen_mat('ScrCoverM', None, 0.0), 0.004 + 0.0009)
    bl.parent = ph
    bl.scale = (0, 0, 0) if False else (1, 1, 1)
    cols, rows = 3, 5
    gap = 0.0015
    tw = (SCR_W - gap * (cols + 1)) / cols
    th = tw * 3 / 4
    tot_h = rows * th + (rows + 1) * gap
    tiles = []
    k = 0
    order = []
    for rr in range(rows):
        for cc in range(cols):
            x = -SCR_W / 2 + gap + tw / 2 + cc * (tw + gap)
            y = tot_h / 2 - gap - th / 2 - rr * (th + gap)
            order.append((abs(rr - 2) + abs(cc - 1), x, y))
    order.sort()
    for k, (dist, x, y) in enumerate(order):
        t = lib.screen_plane(f'Tile{k}', tw, th, gm, 0.004 + 0.0012)
        t.parent = ph
        t.location = (x, y, 0)
        start = TAP_F + 4 + k * 2
        t.scale = (0.001, 0.001, 1)
        t.keyframe_insert('scale', frame=start - 1)
        t.scale = (1, 1, 1)
        t.keyframe_insert('scale', frame=start + 4)
        tiles.append(t)
    # cover appears right at the tap (the big photo turns into the grid)
    bl.hide_render = True
    bl.keyframe_insert('hide_render', frame=TAP_F + 3)
    bl.hide_render = False
    bl.keyframe_insert('hide_render', frame=TAP_F + 4)
    cam = lib.camera(lens=40)
    m0 = Matrix(S['mats'][0])
    pc = m0.translation
    s = (pc.x, pc.y, pc.z)
    key_cam(cam, f0, f1, slide((OWNER_AT[0] - 0.40, OWNER_AT[1] + 0.02, 1.30), s, (0.10, -0.06, 0.0), 40, 0, 0.6))
    S['cam'] = cam
    return S


# ------------------------------------------------------------------ teen (shots 8-9)
TEEN_AT = (1.75, -0.82)
POINT = {'Index': (0, 4, 2), 'Middle': (80, 95, 50), 'Ring': (85, 95, 50), 'Pinky': (88, 95, 50), 'Thumb': (25, 35, 20)}
PHONE_HOLD_L = {'Index': (35, 55, 30), 'Middle': (38, 55, 30), 'Ring': (42, 55, 30), 'Pinky': (55, 60, 30), 'Thumb': (10, 10, 5)}


def shape(c, name, val, f):
    for o in c.meshes:
        sk = o.data.shape_keys
        if sk and name in sk.key_blocks:
            kb = sk.key_blocks[name]
            kb.value = val
            kb.keyframe_insert('value', frame=f)


def teen_scene(n):
    scn = lib.reset()
    lib.render_setup()
    Lr = sets.build_living_room()
    f0, f1 = frames(n)
    scn.frame_start, scn.frame_end = f0, f1
    F = f1 - f0 + 1
    s8, _ = frames(8)
    off = f0 - s8
    Ft = F + off
    tb = lib.load_teen('Teen')
    lib.restyle_teen(tb)
    seq = mocap.Sequence().add('get_up_from_chair', start=0.0, end=2.0, speed=0.45)
    r = apply_seq(tb, seq, s8, TEEN_AT, 0, 0.0, F=Ft)
    hit = sets.raycast_down(Lr['meshes'], TEEN_AT[0], TEEN_AT[1] + 0.05)
    seat_top = hit[0].z if hit else 0.45
    seat_fix(r, tb, seat_top, 0)
    mats, fwd, right = phone_frames(r, 0.30, 0.34, -0.05)
    ph = lib.phone('TeenPhone', PHONE_SCREEN)
    for i in range(off, Ft):
        key_matrix(ph, s8 + i, mats[i])
    Mi = np.array([np.array(m) for m in mats])
    ctr, X, Y, Z = Mi[:, :3, 3], Mi[:, :3, 0], Mi[:, :3, 1], Mi[:, :3, 2]
    w = np.ones(Ft)
    # left hand: four fingers on the back wrapping the right edge, thumb on the left side, pinky under
    pp = ctr - Z * 0.006 - X * 0.018 - Y * 0.035
    rig.grip(r, 'Left', pp, Z, X * 0.85 + Y * 0.45, w, 0.012)
    rig.curl(r, 'Left', PHONE_HOLD_L, w)
    rig.aim_finger(r, 'Left', 'Thumb', ctr - X * 0.040 - Y * 0.01 + Z * 0.0, w)
    # shot 9: he recognises them (15.25 s) and points at the screen with his right index finger
    t9 = (15.30 - 13.60) * FPS
    wp = rig.ramp(Ft, t9, t9 + 0.35 * FPS)
    tip = ctr + Z * (0.0046 + 0.004) + Y * 0.012
    rig.grip(r, 'Right', tip + Z * 0.06 + Y * -0.07 + X * 0.06, -Z * 0.3 + X * -0.2 + np.array([0, 0, -1.0]) * 0.2, -Z + Y * 0.6 - X * 0.3, wp, 0.0)
    rig.curl(r, 'Right', POINT, wp)
    rig.aim_finger(r, 'Right', 'Index', tip, wp)
    thigh_w = 1 - wp
    thigh_rest(r, 'Right', thigh_w)
    # recognition: head pulls back a little, then leans toward the phone
    jolt = rig.ramp(Ft, t9 - 3, t9 + 2, t9 + 6, t9 + 14)
    rig.turn_bone(r, 'Neck', (1, 0, 0), 9, jolt)
    rig.look_at(r, ctr, np.ones(Ft), 60)
    rig.smooth_M(r, 1.0)
    r.M, r.hips = r.M[off:], r.hips[off:]
    r.frames = (f0, f1)
    rig.commit(r)
    # eyes wide + brows up at recognition, blink in shot 8
    gt = s8 + int(t9)
    for k, v in (('eyeWideLeft', 0), ('eyeWideRight', 0), ('browInnerUp', 0), ('browOuterUpLeft', 0), ('browOuterUpRight', 0), ('jawOpen', 0)):
        shape(tb, k, 0, gt - 3)
    for k, v in (('eyeWideLeft', 1), ('eyeWideRight', 1), ('browInnerUp', 0.8), ('browOuterUpLeft', 0.7), ('browOuterUpRight', 0.7), ('jawOpen', 0.25)):
        shape(tb, k, v, gt + 4)
    for k in ('eyeBlinkLeft', 'eyeBlinkRight'):
        shape(tb, k, 0, s8 + 14)
        shape(tb, k, 1, s8 + 16)
        shape(tb, k, 0, s8 + 18)
    S = {'f0': f0, 'f1': f1, 'scn': scn, 'teen': tb, 'r': r, 'phone': ph, 'mats': mats[off:], 'L': Lr}
    lib.area('KeyFace', (TEEN_AT[0] - 0.9, TEEN_AT[1] - 1.3, 1.6), (TEEN_AT[0], TEEN_AT[1], 1.0), 90, (1.0, 0.85, 0.7), 1.2)
    lib.area('Rim', (TEEN_AT[0] + 1.0, TEEN_AT[1] + 0.6, 1.9), (TEEN_AT[0], TEEN_AT[1], 1.1), 110, (0.75, 0.8, 1.0), 0.8)
    return S


def shot8():
    S = teen_scene(8)
    f0, f1 = S['f0'], S['f1']
    cam = lib.camera(lens=38)
    pc = Matrix(S['mats'][0]).translation
    key_cam(cam, f0, f1, push((TEEN_AT[0] + 0.26, TEEN_AT[1] + 0.12, 1.66), (pc.x, pc.y, pc.z), 0.35, 35, 0))
    S['cam'] = cam
    return S


def shot9():
    S = teen_scene(9)
    f0, f1 = S['f0'], S['f1']
    cam = lib.camera(lens=45)
    head = J(S['r'], 'Head')[0]
    pc = Matrix(S['mats'][0]).translation
    s = Vector(head).lerp(pc, 0.45)
    key_cam(cam, f0, f1, orbit((s.x + 0.35, s.y - 1.05, s.z + 0.05), s, -43, 45, 0))
    S['cam'] = cam
    return S


# ------------------------------------------------------------------ arrest (shots 10-11)
PC_STOP_X = 0.0
T1_ARR = (-0.55, 0.34)
T2_ARR = (0.25, 0.36)


def arrest_scene(n):
    scn = lib.reset()
    lib.render_setup()
    Ar = sets.build_arrest()
    f0, f1 = frames(n)
    scn.frame_start, scn.frame_end = f0, f1
    F = f1 - f0 + 1
    s10, _ = frames(10)
    off = f0 - s10
    Ft = F + off
    pc = Ar['pc']
    base = pc.location.copy()
    # police car rolls the last 0.9 m and stops (0 - 0.55 s of shot 10), parked at y = -1.05
    for i in range(off, Ft):
        e = eo(min(1.0, (i / FPS) / 0.55))
        pc.location = base + Vector((PC_STOP_X - 0.9 * (1 - e), -1.05, 0))
        pc.keyframe_insert('location', frame=s10 + i)
    # flashing light bar: red / blue alternating
    lights = [o for o in Ar['pc_meshes'] if 'roof_lights' in o.name]
    red = lib.mat('LB_red', (0.6, 0.02, 0.02), 0.3, 0, (1.0, 0.05, 0.03), 0.0)
    blue = lib.mat('LB_blue', (0.02, 0.05, 0.6), 0.3, 0, (0.05, 0.2, 1.0), 0.0)
    for o in lights:
        o.data.materials.clear()
        o.data.materials.append(red)
        o.data.materials.append(blue)
        mw = o.matrix_world
        cx = sum((mw @ v.co).x for v in o.data.vertices) / max(1, len(o.data.vertices))
        for p in o.data.polygons:
            p.material_index = 0 if (mw @ p.center).x < cx else 1
    lr = lib.area('PolRed', (0, 0, 0), (0, 1, 0), 0, (1.0, 0.08, 0.05), 0.3, 'POINT')
    lb = lib.area('PolBlue', (0, 0, 0), (0, 1, 0), 0, (0.1, 0.25, 1.0), 0.3, 'POINT')
    for L, dx in ((lr, -0.35), (lb, 0.35)):
        L.parent = pc
        L.matrix_parent_inverse = pc.matrix_world.inverted()
        bpy.context.view_layer.update()
    for i in range(off, Ft):
        f = s10 + i
        ph = (i // 4) % 2           # alternate every 4 frames
        for mt, on in ((red, ph == 0), (blue, ph == 1)):
            b = lib.bsdf_of(mt)
            b.inputs['Emission Strength'].default_value = 40.0 if on else 1.5
            b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        lr.data.energy = 900 if ph == 0 else 60
        lb.data.energy = 900 if ph == 1 else 60
        lr.data.keyframe_insert('energy', frame=f)
        lb.data.keyframe_insert('energy', frame=f)
    for mt in (red, blue):
        for fc in mt.node_tree.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'
    for L in (lr, lb):
        for fc in L.data.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'
    # place the light-bar lights over the roof
    bpy.context.scene.frame_set(f0)
    lo, hi = lib.bb_bounds([o for o in Ar['pc_meshes'] if 'Roof_light_bar' in o.name] or Ar['pc_meshes'])
    for L, dx in ((lr, -0.3), (lb, 0.3)):
        L.parent = None
        L.location = Vector(((lo[0] + hi[0]) / 2 + dx, (lo[1] + hi[1]) / 2 + 0.0, hi[2] + 0.15))
    for i in range(off, Ft):
        bpy.context.scene.frame_set(s10 + i)
        lo, hi = lib.bb_bounds([o for o in Ar['pc_meshes'] if 'Roof_light_bar' in o.name])
        for L, dx in ((lr, -0.3), (lb, 0.3)):
            L.location = Vector(((lo[0] + hi[0]) / 2 + dx, (lo[1] + hi[1]) / 2, hi[2] + 0.15))
            L.keyframe_insert('location', frame=s10 + i)
    # thieves on the curb side, facing the car, hands behind their backs, heads down
    t1, t2 = lib.load_cool_man('Thief1'), lib.load_fool('Thief2', 1.86)
    lib.restyle_fool(t2)
    capo = lib.cap('RedCap')
    fit_cap_rest(t2, capo)
    S = {'f0': f0, 'f1': f1, 'scn': scn, 't1': t1, 't2': t2, 'cap': capo, 'Ar': Ar}
    seq1 = mocap.Sequence().add('idle_standing', start=0.0, end=3.8)
    seq2 = mocap.Sequence().add('idle_standing', start=0.3, end=3.9)
    r1 = apply_seq(t1, seq1, s10, T1_ARR, 8, 0.15, F=Ft)
    r2 = apply_seq(t2, seq2, s10, T2_ARR, -6, 0.15, F=Ft)
    w = np.ones(Ft)
    for r in (r1, r2):
        P = target_fk(r)
        T = r.T
        hp = P[:, T.map['Hips']]
        l, rr = P[:, T.map['LeftUpLeg']], P[:, T.map['RightUpLeg']]
        right = rr - l
        right[:, 2] = 0
        right /= np.linalg.norm(right, axis=1, keepdims=True)
        fwd = np.cross(right, [0, 0, 1.0]) * -1
        back = -fwd
        for side, s in (('Left', -1), ('Right', 1)):
            pt = hp + back * 0.17 + right * s * 0.035 + np.array([0, 0, 0.02])
            hand_on(r, side, pt, fwd * 0.6 + right * -s * 0.8, right * -s * 0.5 + np.array([0, 0, -1.0]) * 0.5 + back * 0.2, w, RELAX, 0.02)
        rig.turn_bone(r, 'Neck', right[0], -22, w)
        rig.turn_bone(r, 'Head', right[0], -14, w)
        rig.smooth_M(r, 1.0)
        r.M, r.hips = r.M[off:], r.hips[off:]
        r.frames = (f0, f1)
        rig.commit(r)
    S['r1'], S['r2'] = r1, r2
    fit_cap(S, r2)
    lib.area('RimBlue', (-1.0, 4.5, 3.0), (0, 0.6, 1.2), 600, (0.55, 0.68, 1.0), 2.5)
    lib.area('Fill', (2.5, 3.0, 2.0), (0, 0.6, 1.2), 150, (1.0, 0.8, 0.6), 2.5)
    return S


def shot10():
    S = arrest_scene(10)
    f0, f1 = S['f0'], S['f1']
    cam = lib.camera(lens=28)
    s = (-0.15, 0.55, 1.15)
    key_cam(cam, f0, f1, pull((1.45, 0.55, 1.35), (-0.15, 0.30, 1.15), 0.70, 28, 0))
    S['cam'] = cam
    return S


def shot11():
    S = arrest_scene(11)
    f0, f1 = S['f0'], S['f1']
    cam = lib.camera(lens=24)
    s = (-0.15, -0.2, 0.9)
    key_cam(cam, f0, f1, crane((-1.8, 4.6, 1.9), s, 5.5, -0.15, 24, 0))
    S['cam'] = cam
    return S
