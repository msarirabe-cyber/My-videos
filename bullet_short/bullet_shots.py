"""Shots of the bullet Short. Every shot is built from scratch in its own Blender session and keeps the
global frame numbers of the edit (24 fps). build(shot) returns the scene; sound events go to
build/bullet/events_<shot>.json for the mixer."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion, Euler
import kit, lib
from kit import fwd, left, smooth
import bullet_sets as sets, bullet_chars as chars
from bullet_timing import SHOTS, TOTAL_FRAMES, FPS
EVENTS = {}

def ev(kind, frame):
    EVENTS.setdefault(kind, []).append(int(frame))

def base_scene(f0, f1):
    s = kit.setup_render(True, shutter=0.5)
    s.frame_start, s.frame_end = f0, f1
    return s

def shot_camera(lens=35, dof=None):
    c = lib.camera('Cam', lens); c.data.clip_end = 3000
    if dof is not None:
        c.data.dof.use_dof = True; c.data.dof.focus_object = dof[0]; c.data.dof.aperture_fstop = dof[1]
    return c

# ---------------------------------------------------------------- props
def bullet_obj(name='bullet'):
    """.45 Colt lead bullet, nose along local -Y, length 22 mm (slightly enlarged for screen readability)."""
    bm = bmesh.new()
    prof = [(0.0, 0.012), (0.0035, 0.0115), (0.0058, 0.006), (0.0062, 0.0), (0.0062, -0.009), (0.0058, -0.0105), (0.0, -0.0105)]
    seg = 32; rings = []
    for r, y in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), -y, r * math.sin(2 * math.pi * i / seg))) for i in range(seg)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = lib.mat('lead', (0.42, 0.42, 0.44), 0.35, metal=0.85)
    o = lib.mesh_obj(name, bm, m, smooth=True)
    o.scale = (1.6, 1.6, 1.6)
    return o

def heat_trail(name, length=1.1, r0=0.0045):
    """Glowing heat trail behind the bullet: a tapered tube along +Y (behind the nose), fading out."""
    bm = bmesh.new(); seg = 16; n = 24; rings = []
    for k in range(n + 1):
        u = k / n
        r = r0 * (1 - 0.85 * u) + 0.002
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), 0.012 + length * u, r * math.sin(2 * math.pi * i / seg))) for i in range(seg)])
    for r0_, r1_ in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r0_[i], r0_[j], r1_[j], r1_[i]))
    m = kit.emissive_fade_mat(name + '_m', (1.0, 0.32, 0.05), strength=3.0, axis=1, invert=True, power=3.0)
    o = lib.mesh_obj(name, bm, m, smooth=True)
    o.color = (1, 1, 1, 0.55)
    return o

def shock_ring(name, at, normal, f, life=20, r_end=0.18):
    """An expanding, fading air ring left behind by the bullet."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, radius=1.0, segments=48)
    o = lib.mesh_obj(name, bm, None)
    sk = o.modifiers.new('w', 'WIREFRAME'); sk.thickness = 0.06
    m = kit.emissive_fade_mat(name + '_m', (1.0, 0.85, 0.7), strength=2.0, axis=2)
    nt = m.node_tree
    o.data.materials.append(m)
    o.location = at
    o.rotation_euler = Vector(normal).to_track_quat('Z', 'Y').to_euler()
    o.color = (1, 1, 1, 0.0)
    for k, (ff, sc, al) in enumerate(((f - 1, 0.01, 0.0), (f, 0.02, 0.5), (f + life // 3, r_end * 0.6, 0.3), (f + life, r_end, 0.0))):
        o.scale = (sc, sc, sc); o.keyframe_insert('scale', frame=ff)
        kit.key_alpha(o, ff, al)
    return o

# ---------------------------------------------------------------- shot A: the bullet in slow motion
def build_A():
    f0, f1 = SHOTS['A']
    s = base_scene(f0, f1)
    farm = sets.build_farm(interior=False)
    b = bullet_obj()
    trail = heat_trail('trail')
    start = sets.TREE + Vector((-7.0, -2.6, 1.55))
    end = sets.TREE + Vector((-2.1, -0.75, 1.55))
    d = (end - start).normalized()
    up = Vector((0, 0, 1)); r = d.cross(up).normalized()
    # speed ramp: fast for the first 6 frames, then snaps into slow motion
    def pos(f):
        t = f - f0
        if t <= 6: return start + d * (2.2 * t / 6.0)
        return start + d * (2.2 + (t - 6) * ((end - start).length - 2.2) / (f1 - f0 - 6))
    rot0 = d.to_track_quat('-Y', 'Z')
    for f in range(f0 - 1, f1 + 2):
        p = pos(f)
        b.location = p; b.keyframe_insert('location', frame=f)
        spin = (f - f0) * (0.9 if f - f0 > 6 else 2.5)
        q = rot0 @ Quaternion(Vector((0, -1, 0)), spin)
        b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f)
        trail.location = p; trail.keyframe_insert('location', frame=f)
        trail.rotation_mode = 'QUATERNION'; trail.rotation_quaternion = rot0; trail.keyframe_insert('rotation_quaternion', frame=f)
    lib.linear_keys(b); lib.linear_keys(trail)
    for i, f in enumerate(range(f0 + 8, f1 - 4, 9)):
        shock_ring(f'ring{i}', pos(f) - d * 0.03, d, f)
    cam = shot_camera(35, dof=(b, 2.0))
    B = lambda f: pos(f)
    # keys relative to the bullet: (frame, offset in (d, r, up) basis, target lead, roll, lens)
    rel = [(0, (-0.9, 0.7, 0.25), 0.05, 0, 30), (8, (-0.35, 0.45, 0.12), 0.05, -12, 42), (20, (0.05, 0.32, 0.06), 0.0, -28, 55),
           (32, (0.32, 0.05, 0.3), 0.0, 8, 45), (44, (0.25, -0.3, -0.06), 0.0, 32, 70), (56, (0.0, -0.17, 0.02), 0.0, 6, 105),
           (68, (-0.3, -0.12, -0.24), 0.0, -18, 60), (80, (-0.45, 0.22, 0.08), 0.1, -6, 40), (92, (-0.55, 0.3, 0.14), 0.25, 4, 36),
           (102, (-0.7, 0.38, 0.2), 0.4, 0, 32)]
    keys = []
    for fr, (a_, b_, c_), lead, roll, lens in rel:
        f = f0 + fr
        keys.append((f, B(f) + d * a_ + r * b_ + up * c_, B(f) + d * lead, roll, lens))
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(f0, 1.0)], amp=0.004, decay=6), seed=3)
    ev('whoosh_slow', f0 + 6); ev('whoosh_fast', f0)
    for i, f in enumerate(range(f0 + 8, f1 - 4, 9)):
        if i % 2 == 0: ev('ring', f)
    return s

# ---------------------------------------------------------------- shots B + C: the argument, out of the window, the brother
HP = Vector((-0.75, -0.15, sets.HOUSE['floor']))      # Henry's spot (inside)
GP = Vector((0.55, -0.55, sets.HOUSE['floor']))       # girlfriend's starting spot
BROTHER = Vector((4.22, 0.05, 0.0))                   # outside the east window, peering in

def henry_yelling(h, f0, f1):
    """Big angry gestures: point, throw both arms out, shake a fist, chop; leaning in; jaw opening in syllables."""
    yaw = math.atan2(-(GP.x - HP.x), -(GP.y - HP.y)) * -1
    to_g = (GP - HP); to_g.z = 0; to_g.normalize()
    yaw = math.atan2(to_g.x, -to_g.y)
    F, Lt = fwd(yaw), left(yaw)
    beats = [(0, 'point'), (14, 'out'), (26, 'fist'), (38, 'chop'), (50, 'point'), (62, 'out'), (76, 'fist'), (90, 'point'),
             (104, 'out'), (118, 'chop'), (132, 'fist'), (146, 'point'), (160, 'out'), (174, 'fist'), (190, 'out'), (210, 'point')]
    def pose_for(kind, k):
        """target (wrist L, wrist R, elbow poles, palms, curls) for a gesture"""
        sh = h.P('chest')
        if kind == 'point':
            return dict(R=(sh + F * 0.55 + Lt * -0.12 + Vector((0, 0, 0.12)), F * 1 + Vector((0, 0, 0.15)), -Lt, 'point'),
                        L=(h.P('hips') + Lt * 0.22 + F * 0.05, Vector((0, 0, -1)), Lt, 0.5))
        if kind == 'out':
            return dict(R=(sh + F * 0.25 - Lt * 0.5 + Vector((0, 0, 0.05)), -Lt * 0.6 + F * 0.4, Vector((0, 0, 1)), 0.25),
                        L=(sh + F * 0.25 + Lt * 0.5 + Vector((0, 0, 0.05)), Lt * 0.6 + F * 0.4, Vector((0, 0, 1)), 0.25))
        if kind == 'fist':
            return dict(R=(sh + F * 0.32 - Lt * 0.2 + Vector((0, 0, 0.22)), F * 0.3 + Vector((0, 0, 1)), -F, 1.5),
                        L=(h.P('hips') + Lt * 0.24 + F * 0.08, Vector((0, 0, -1)), Lt, 0.6))
        if kind == 'chop':
            return dict(R=(sh + F * 0.45 - Lt * 0.1 + Vector((0, 0, -0.05)), F, Lt, 0.05),
                        L=(sh + F * 0.2 + Lt * 0.35 + Vector((0, 0, -0.15)), F * 0.5 + Lt * 0.5, Vector((0, 0, 1)), 0.3))
    keyf = [f0 + b for b, _ in beats if f0 + b <= f1]
    kinds = [k for b, k in beats if f0 + b <= f1]
    for f in range(f0, f1 + 1):
        # interpolate between gesture beats (ease in/out, quick snap at the start of each beat)
        i = max(0, max(k for k, kf in enumerate(keyf) if kf <= f))
        j = min(i + 1, len(keyf) - 1)
        span = max(1, keyf[j] - keyf[i]) if j != i else 1
        u = min(1.0, (f - keyf[i]) / min(span, 6))          # reach each gesture in ~6 frames
        kit.stand(h, HP, yaw, stance=0.13, pitch=0.1 + 0.05 * math.sin(f * 0.6))
        A_, B_ = pose_for(kinds[max(0, i - 1)], 0), pose_for(kinds[i], 0)
        h.bend('spine1', 0.06 + 0.04 * math.sin(f * 0.45), Lt)
        for s, sg in (('L', 1), ('R', -1)):
            pa, pb = A_[s], B_[s]
            w = pa[0].lerp(pb[0], smooth(u)) + Vector((0, 0, 0.02 * math.sin(f * 1.3 + sg)))
            fd = pa[1].lerp(pb[1], smooth(u))
            h.arm_ik(s, w - (h.P('hips') - HP) * 0 , Lt * sg * 0.8 + Vector((0, 0, -0.6)) - F * 0.2)
            h.hand(s, fd, pb[2])
            c = pb[3]
            if c == 'point':
                h.curl(s, [0.05, 1.4, 1.5, 1.5], thumb=0.6)
            else:
                h.curl(s, c, thumb=min(1.0, c * 0.7))
        # head juts toward her; jaw syllables
        h.look(to_g + Vector((0, 0, -0.05 + 0.04 * math.sin(f * 0.9))), w_neck=0.6)
        jaw = 0.18 + 0.12 * max(0.0, math.sin(f * 1.7)) if (f - f0) % 40 < 30 else 0.05
        if 'jaw' in h.map: h.rot('jaw', Quaternion(Lt, jaw))
        h.commit(f)

def girl_backing(g, f0, f1, sound):
    """She backs away from Henry in three short steps, hands coming up to her face, crying."""
    to_h = (HP - GP); to_h.z = 0; to_h.normalize()
    yaw = math.atan2(to_h.x, -to_h.y)
    F, Lt = fwd(yaw), left(yaw)
    back = -F
    stance = 0.09
    pl = [('L', GP + Lt * stance, f0 - 100), ('R', GP - Lt * stance, f0 - 100)]
    steps = [(f0 + 30, 'R', 0.26), (f0 + 62, 'L', 0.5), (f0 + 96, 'R', 0.74), (f0 + 128, 'L', 0.86)]
    for fl, sd, dist in steps:
        sg = 1 if sd == 'L' else -1
        pl.append((sd, GP + back * dist + Lt * sg * stance, fl))
    def upper(a, f, yaw_, sw):
        u = smooth((f - (f0 + 20)) / 30.0)
        # hands rise from her sides to her face
        head = a.P('head')
        for s, sg in (('L', 1), ('R', -1)):
            hang = a.P('hips') + Lt * sg * 0.26 + F * 0.02 + Vector((0, 0, -0.05))
            face = head + F * 0.1 + Lt * sg * 0.045 + Vector((0, 0, -0.02))
            w = hang.lerp(face - F * 0.06 - Vector((0, 0, 0.06)), u)
            a.arm_ik(s, w, Lt * sg * 0.9 + Vector((0, 0, -0.7)))
            fd = (Vector((0, 0, -1)).lerp(Vector((0, 0, 1)) + F * 0.3, u)).normalized()
            pm = (-Lt * sg).lerp(-F, u)
            a.hand(s, fd, pm)
            a.curl(s, 0.35 + 0.25 * u, thumb=0.3)
    def look(f):
        sob = 0.06 * math.sin(f * 1.1) * smooth((f - f0 - 40) / 30)
        return to_h + Vector((0, 0, -0.25 - sob)) * smooth((f - f0 - 20) / 40) + Vector((0, 0, 0.05))
    kit.gait(g, pl, f0, f1, swing=9, lift=0.05, yaw_fn=lambda f: yaw, pitch=-0.05, bob=0.01, upper=upper, look=look,
             sound=sound)
    # shoulders shake while she sobs
    for f in range(f0, f1 + 1):
        pass
    # face: crying
    for f, vals in ((f0, dict(browInnerUp=0.3, mouthFrownLeft=0.3, mouthFrownRight=0.3, eyeSquintLeft=0.2, eyeSquintRight=0.2)),
                    (f0 + 30, dict(browInnerUp=1.0, mouthFrownLeft=0.9, mouthFrownRight=0.9, eyeSquintLeft=0.7, eyeSquintRight=0.7, eyesClosed=0.35, mouthOpen=0.25)),
                    (f1, dict(browInnerUp=1.0, mouthFrownLeft=1.0, mouthFrownRight=1.0, eyeSquintLeft=0.8, eyeSquintRight=0.8, eyesClosed=0.5, mouthOpen=0.35))):
        g.shape(f, **vals)

def brother_watching(b, f0, f1):
    """The brother stands outside at the window, peering in; jaw clenches, eyes narrow (frown shape)."""
    to_w = Vector((sets.HOUSE['x1'], sets.WINDOW['c'][1] + 0.25, 0)) - BROTHER; to_w.z = 0; to_w.normalize()
    yaw = math.atan2(to_w.x, -to_w.y)
    F, Lt = fwd(yaw), left(yaw)
    for f in range(f0, f1 + 1):
        kit.stand(b, BROTHER, yaw, stance=0.14, pitch=0.12)
        u = smooth((f - (f0 + 40)) / 20.0)
        # fists clench at his sides
        kit.arms_hang(b, yaw, swingL=0.05, swingR=0.05, curl=0.4 + 1.0 * u, elbow=0.25 + 0.15 * u, spread=0.14)
        b.look(F + Vector((0, 0, -0.08)) + Lt * 0.1, w_neck=0.5)
        b.commit(f)
    b.shape(f0, frown=0.0); b.shape(f0 + 40, frown=0.0); b.shape(f0 + 58, frown=1.0)

def frown_key(a, strength=0.006):
    """Shape key 'frown' for the auto-rigged brother: brows pulled down and in, upper lids lowered."""
    body = a.meshes[0]
    if not body.data.shape_keys: body.shape_key_add(name='Basis')
    k = body.shape_key_add(name='frown', from_mix=False)
    ev_ = kit.eval_verts(body)
    Ri = a.root.matrix_world.inverted()
    head = a.P('head'); top = a.P('head_end')
    H = (top - head).length
    brow_z = head.z + H * 0.42; eye_z = head.z + H * 0.3
    front = min((Ri @ p).y for p in ev_ if abs((Ri @ p).z - eye_z) < 0.02 and abs((Ri @ p).x) < 0.05)
    for v in body.data.vertices:
        p = Ri @ ev_[v.index]
        if p.y > front + 0.035 or abs(p.x) > 0.065: continue
        if brow_z - 0.03 < p.z < brow_z + 0.03:
            w = (1 - abs(p.z - brow_z) / 0.03) * (1 - abs(p.x) / 0.065)
            k.data[v.index].co = v.co + Vector((-p.x * 0.12, 0, -strength * w * 1.3)) / body.matrix_world.to_scale().x
        elif eye_z - 0.006 < p.z <= brow_z - 0.03:
            w = 0.5 * (1 - abs(p.x) / 0.065)
            k.data[v.index].co = v.co + Vector((0, 0, -strength * w * 0.5)) / body.matrix_world.to_scale().x
    return k

def build_BC():
    f0, f1 = SHOTS['BC']
    s = base_scene(f0, f1)
    farm = sets.build_farm(interior=True)
    h = chars.make_henry('henry')
    h.map['jaw'] = 'n108'
    g = chars.make_girl()
    b = chars.make_brother()
    frown_key(b)
    steps = []
    henry_yelling(h, f0, f1); h.finalize()
    girl_backing(g, f0, f1, steps); g.finalize()
    brother_watching(b, f0, f1); b.finalize()
    for f in steps: ev('step_wood', f)
    # warm bounce light on the brother's face outside the window (he faces away from the sun)
    lib.light('face_fill', 'AREA', BROTHER + Vector((-0.2, -0.9, 1.8)), 60, col=(1.0, 0.85, 0.7), size=0.8).rotation_euler = (math.radians(70), 0, math.radians(-15))
    cam = shot_camera(24)
    W = Vector((sets.HOUSE['x1'], sets.WINDOW['c'][1], sets.WINDOW['sill'] + 0.28))   # centre of the open lower sash
    mid = (HP + GP) / 2 + Vector((0, 0, 1.45))
    hh = HP + Vector((0, 0, 1.6)); gg = GP + Vector((0, 0, 1.5))
    face_b = BROTHER + Vector((0, 0, 1.68))
    keys = [
        (f0, mid + Vector((-1.4, -1.3, 0.25)), mid, -12, 22),            # whip in from the side
        (f0 + 12, hh + Vector((0.55, -0.85, 0.0)), hh, 6, 30),          # on Henry yelling
        (f0 + 26, mid + Vector((0.2, -1.6, 0.6)), mid, -8, 22),         # swing high
        (f0 + 40, gg + Vector((-0.75, -0.75, -0.05)), gg, 10, 32),      # her crying
        (f0 + 56, mid + Vector((1.5, -0.7, -0.35)), mid, -14, 20),      # low orbit
        (f0 + 72, hh + Vector((-0.45, -0.95, 0.25)), hh, 12, 34),       # his angry face
        (f0 + 88, mid + Vector((0.9, 1.0, 0.3)), mid, -6, 22),          # behind them
        (f0 + 104, gg + Vector((0.6, -0.8, 0.1)), gg, 8, 34),
        (f0 + 122, mid + Vector((-1.1, 0.9, 0.5)), mid, -10, 22),
        (f0 + 140, hh + Vector((0.65, -0.65, -0.1)), hh, 14, 30),
        (f0 + 156, mid + Vector((1.4, 0.3, 0.2)), mid, -4, 22),
        (f0 + 164, W + Vector((-0.6, 0.0, 0.0)), mid, 0, 20),            # pull back to the window
        (f0 + 176, W + Vector((0.45, 0.02, 0.0)), mid + Vector((0.5, 0, 0)), 0, 20),   # through the open sash
        (f0 + 188, W + Vector((1.4, -0.6, 0.15)), W + Vector((0.3, 0.6, 0.1)), 18, 22),  # swing round outside
        (f0 + 200, face_b + Vector((0.95, -0.55, 0.05)), face_b, 10, 28),
        (f0 + 214, face_b + Vector((0.55, -0.3, 0.0)), face_b, -6, 45),            # push in
        (f1, face_b + Vector((0.35, -0.2, 0.0)), face_b, 0, 70),                    # crash in on the face
    ]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(f0 + 12, 0.6), (f0 + 72, 0.6), (f0 + 140, 0.6), (f0 + 214, 1.0)], amp=0.01, decay=5), seed=7)
    ev('yell', f0 + 2); ev('yell', f0 + 50); ev('yell', f0 + 104); ev('yell', f0 + 160)
    ev('sob', f0 + 40); ev('sob', f0 + 120)
    ev('whoosh_fast', f0 + 164); ev('whoosh_fast', f0 + 188); ev('sting', f0 + 214)
    return s

BUILDERS = {'A': build_A, 'BC': build_BC}

def build(shot):
    EVENTS.clear()
    s = BUILDERS[shot]()
    os.makedirs(os.path.join(REPO, 'build', 'bullet'), exist_ok=True)
    json.dump(EVENTS, open(os.path.join(REPO, 'build', 'bullet', f'events_{shot}.json'), 'w'))
    return s
