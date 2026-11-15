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
    """Slow motion: the bullet flies along its trajectory toward the big tree, spinning slowly with a heat
    trail. The camera follows it calmly - trailing just behind and beside it with a gentle drift - while the
    tree grows ahead. The bullet stays sharp and centred."""
    f0, f1 = SHOTS['A']
    s = base_scene(f0, f1)
    s.render.motion_blur_shutter = 0.5
    farm = sets.build_farm(interior=False)
    b = bullet_obj()
    trail = heat_trail('trail', length=0.6)
    start = sets.TREE + Vector((-9.0, -3.3, 1.55))
    end = sets.TREE + Vector((-1.6, -0.55, 1.55))           # stops ~1 m short of the trunk (it lodges in scene E)
    d = (end - start).normalized()
    up = Vector((0, 0, 1)); r = d.cross(up).normalized()
    def pos(f): return start.lerp(end, smooth((f - f0) / (f1 - f0)) * 0.25 + 0.75 * (f - f0) / (f1 - f0))
    rot0 = d.to_track_quat('-Y', 'Z')
    for f in range(f0 - 1, f1 + 2):
        p = pos(f)
        b.location = p; b.keyframe_insert('location', frame=f)
        b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = rot0 @ Quaternion(Vector((0, -1, 0)), 0.06 * (f - f0))
        b.keyframe_insert('rotation_quaternion', frame=f)
        trail.location = p; trail.keyframe_insert('location', frame=f)
        trail.rotation_mode = 'QUATERNION'; trail.rotation_quaternion = rot0; trail.keyframe_insert('rotation_quaternion', frame=f)
    lib.linear_keys(b); lib.linear_keys(trail)
    cam = shot_camera(40, dof=(b, 2.8))
    prev = None
    for f in range(f0, f1 + 1):
        u = (f - f0) / (f1 - f0)
        p = pos(f)
        side = 0.09 + 0.04 * math.sin(u * math.pi * 1.5)          # gentle drift, nearly straight behind
        e = p - d * (0.6 - 0.15 * u) + r * side + up * (0.07 + 0.03 * math.sin(u * math.pi))
        cam.location = e
        rot = lib.look_rot(e, p, 0.0)
        if prev is not None: rot.make_compatible(prev)
        prev = rot; cam.rotation_euler = rot
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    lib.linear_keys(cam)
    ev('whoosh_slow', f0); ev('whoosh_slow', f0 + 40)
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
        u = smooth((f - (f0 + 4)) / 26.0)
        # hands rise from her sides to her face
        head = a.P('head')
        for s, sg in (('L', 1), ('R', -1)):
            hang = a.P('hips') + Lt * sg * 0.4 + F * 0.06 + Vector((0, 0, 0.08))     # outside the skirt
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
        (f0 + 200, face_b + Vector((-0.42, -0.85, 0.08)), face_b, 10, 24),     # round to his front (window side)
        (f0 + 214, face_b + Vector((-0.6, -0.6, 0.02)), face_b, -6, 28),           # push in
        (f1, face_b + Vector((-0.55, -0.4, 0.0)), face_b + Vector((0, 0, -0.05)), 0, 32),                   # in on the face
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

# ================================================================ yard shots D-J
H_POS = sets.TREE + Vector((-3.0, -1.1, 0.0))          # where Henry stands (back to the big tree)
HIT = sets.TREE + Vector((-0.44, -0.12, 1.62))        # where the bullet lodges in the trunk (chest/head height)
B_STOP = sets.TREE + Vector((-7.6, -2.8, 0.0))        # where the brother stops to shoot
B_FROM = sets.TREE + Vector((-14.5, -5.4, 0.0))

def yaw_to(src, dst):
    d = Vector(dst) - Vector(src); d.z = 0; d.normalize(); return math.atan2(d.x, -d.y)

def yard(interior=False):
    farm = sets.build_farm(interior=interior)
    return farm

def muzzle_flash(name, at, direction, f):
    """Muzzle flash: bright emission cone + a point light for 2 frames, then a smoke puff."""
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=0.05, radius2=0.0, depth=0.22)
    o = lib.mesh_obj(name, bm, lib.emission_mat(name + '_m', (1.0, 0.75, 0.35), 40.0))
    o.location = Vector(at) + Vector(direction).normalized() * 0.11
    o.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    kit.keyed_visibility(o, [(f, f + 1)])
    L = lib.light(name + '_light', 'POINT', at, 0.0, col=(1.0, 0.8, 0.5), size=0.05)
    for ff, e in ((f - 1, 0.0), (f, 4000.0), (f + 2, 0.0)):
        L.data.energy = e; L.data.keyframe_insert('energy', frame=ff)
    return o

def puff(name, at, f, life=40, r1=0.6, col=(0.7, 0.68, 0.64), drift=Vector((0, 0, 0.3)), density=6.0):
    o = lib.sphere(name, 1.0, at, None, seg=16)
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (*col, 1)
    oi = nt.nodes.new('ShaderNodeObjectInfo'); tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; nt.links.new(tc.outputs['Object'], gr.inputs['Vector'])
    a1 = nt.nodes.new('ShaderNodeMath'); a1.operation = 'MULTIPLY'; nt.links.new(nz.outputs['Fac'], a1.inputs[0]); nt.links.new(gr.outputs['Fac'], a1.inputs[1])
    a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'MULTIPLY'; nt.links.new(a1.outputs[0], a2.inputs[0]); nt.links.new(oi.outputs['Alpha'], a2.inputs[1])
    a3 = nt.nodes.new('ShaderNodeMath'); a3.operation = 'MULTIPLY'; a3.inputs[1].default_value = density; nt.links.new(a2.outputs[0], a3.inputs[0])
    nt.links.new(a3.outputs[0], vol.inputs['Density']); nt.links.new(vol.outputs[0], out.inputs['Volume'])
    o.data.materials.append(m); o.color = (1, 1, 1, 0)
    for ff, sc, al, dp in ((f - 1, 0.02, 0.0, 0.0), (f, r1 * 0.25, 1.0, 0.0), (f + life // 3, r1 * 0.7, 0.7, 0.4), (f + life, r1, 0.0, 1.0)):
        o.scale = (sc,) * 3; o.keyframe_insert('scale', frame=ff)
        o.location = Vector(at) + drift * dp; o.keyframe_insert('location', frame=ff)
        kit.key_alpha(o, ff, al)
    kit.keyed_visibility(o, [(f, f + life)])          # volumes cost a lot even when faded: render only while alive
    return o

def chips(name, at, normal, f, n=40, speed=3.0, size=0.025, seed=1, col=(0.55, 0.38, 0.22), life=40, slow=1.0):
    """Wood chips / bark splinters thrown from `at`: ballistic paths (gravity), tumbling; they land on the ground."""
    rng = random.Random(seed)
    wood = lib.wood_mat(name + '_wood', col, scale=30)
    out = []
    N = Vector(normal).normalized()
    for i in range(n):
        o = lib.box(f'{name}_{i}', (size * rng.uniform(0.4, 1.0), size * rng.uniform(0.15, 0.35), size * rng.uniform(1.0, 2.5)), at, wood)
        v = (N + Vector((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(-0.2, 1.0)))).normalized() * speed * rng.uniform(0.5, 1.2)
        spin = Vector((rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-9, 9)))
        p = Vector(at); vel = v.copy(); landed = False
        kit.keyed_visibility(o, [(f, 100000)])
        for k in range(0, life + 1):
            ff = f + k
            dt = slow / FPS
            if not landed:
                p = p + vel * dt; vel.z -= 9.81 * dt
                if p.z <= size * 0.2:
                    p.z = size * 0.2; landed = True
            o.location = p; o.keyframe_insert('location', frame=ff)
            o.rotation_euler = (spin * (k * slow / FPS) if not landed else o.rotation_euler); o.keyframe_insert('rotation_euler', frame=ff)
        out.append(o)
    return out

def scratch(henry, name):
    """Tiny scratch line on Henry's left cheek (no blood), parented to the head; hidden until the graze."""
    pts = kit.actor_points(henry, ('Skin_Head',), dense=0.004)
    O, X, Y, Z = kit.head_frame(henry)
    loc = [Vector(((p - O).dot(X), (p - O).dot(Y), (p - O).dot(Z))) for p in pts]
    cheek = [q for q in loc if 0.035 < q.x < 0.06 and abs(q.z - 0.0) < 0.03]
    if not cheek: return None
    c = min(cheek, key=lambda q: q.y)
    bm = bmesh.new()
    vs = [bm.verts.new(c + Vector((-0.012, -0.0015, 0.004))), bm.verts.new(c + Vector((0.012, -0.0015, -0.003))),
          bm.verts.new(c + Vector((0.012, -0.0015, -0.0015))), bm.verts.new(c + Vector((-0.012, -0.0015, 0.0055)))]
    bm.faces.new(vs)
    Mh = Matrix(((X.x, Y.x, Z.x, O.x), (X.y, Y.y, Z.y, O.y), (X.z, Y.z, Z.z, O.z), (0, 0, 0, 1)))
    bmesh.ops.transform(bm, matrix=Mh, verts=bm.verts)
    o = lib.mesh_obj(name, bm, lib.mat('scratch', (0.45, 0.12, 0.1), 0.6))
    o.parent = henry.root; bpy.context.view_layer.update(); lib.bone_parent(o, henry.arm, henry.map['head'])
    return o

def build_D():
    f0, f1 = SHOTS['D']
    s = base_scene(f0, f1)
    yard()
    h = chars.make_henry('henry'); b = chars.make_brother(); gun = chars.revolver('revolver')
    yh = yaw_to(H_POS, B_STOP)
    for f in range(f0, f1 + 1):
        kit.stand(h, H_POS, yh, stance=0.12)
        u = smooth((f - (f0 + 30)) / 10.0)        # he notices and raises his hands a little
        kit.arms_hang(h, yh, swingL=0.1 + 0.6 * u, swingR=0.1 + 0.6 * u, curl=0.3, elbow=0.3 + 0.9 * u, spread=0.15 + 0.2 * u)
        h.look(fwd(yh) + Vector((0, 0, 0.0)), w_neck=0.4); h.commit(f)
    h.finalize()
    yb = yaw_to(B_FROM, B_STOP)
    d = (B_STOP - B_FROM); n = 7; stride = d.length / (n - 0.5)
    pl = kit.steps_line(B_FROM, d, n, stride, f0 - 4, 6, stance=0.12)
    steps = []
    fire = f0 + 45                                    # 'shot at him' ~15.8 s
    aim_up = f0 + 34
    head_t = H_POS + Vector((0, 0, 1.62))
    def upper(a, f, yaw, sw):
        F, Lt = fwd(yaw), left(yaw)
        u = smooth((f - aim_up) / 6.0)
        kick = 0.35 * math.exp(-max(0, f - fire) / 3.0) if f >= fire else 0.0
        # left arm swings, right arm carries the gun then raises it to aim at Henry's head
        kit.arms_hang(a, yaw, swingL=-sw, swingR=sw * (1 - u), curl=0.4)
        if u > 0:
            sh = a.P('Rarm')
            aim = (head_t - (a.root.matrix_world @ sh)).normalized()
            wrist_hang = a.P('hips') - Lt * 0.24 + F * 0.05
            wrist_aim = sh + aim * 0.56
            w = wrist_hang.lerp(wrist_aim, u) + Vector((0, 0, 0.12 * kick))
            a.arm_ik('R', w, -Lt * 0.6 + Vector((0, 0, -0.8)))
            fd = (Vector((0, 0, -1)) + F * 1.2).normalized().lerp(aim + Vector((0, 0, kick)), u).normalized()
            a.hand('R', fd, Lt)
        a.curl('R', 1.3, thumb=0.8)
    kit.gait(b, pl, f0, f1, swing=6, lift=0.1, yaw_fn=lambda f: yb, pitch=0.18, arm_amp=0.5, upper=upper, sound=steps,
             look=lambda f: (head_t - b.root.matrix_world @ b.P('head')).normalized() if False else fwd(yb) + Vector((0, 0, 0.02)))
    b.finalize()
    s.frame_set(f0); b.sync(f0)
    kit.place_in_hand(b, 'R', gun, palm_off=0.026, along=-0.01)
    # muzzle flash + smoke at the shot
    s.frame_set(fire); bpy.context.view_layer.update()
    mz = gun.matrix_world @ Vector(gun['muzzle'])
    dirn = (head_t - mz).normalized()
    muzzle_flash('flash', mz, dirn, fire)
    puff('gunsmoke', mz + dirn * 0.12, fire, life=30, r1=0.25, col=(0.55, 0.53, 0.5), drift=dirn * 0.5 + Vector((0, 0, 0.25)), density=2)
    for f in steps: ev('step_dirt', f)
    ev('gunshot', fire); ev('whoosh_fast', fire - 10)
    cam = shot_camera(28)
    bpos = lambda f: b.root.matrix_world @ b.P('hips') if False else None
    def BP(f):
        b.sync(f); return b.P('chest')
    keys = [(f0, BP(f0) + Vector((1.6, -2.4, 0.2)), BP(f0), -10, 24),
            (f0 + 10, BP(f0 + 10) + Vector((-0.6, -2.0, 0.6)), BP(f0 + 10), 8, 26),
            (f0 + 20, BP(f0 + 20) + Vector((-2.0, 0.4, -0.3)), BP(f0 + 20), -14, 24),
            (f0 + 30, BP(f0 + 30) + Vector((0.6, 1.6, 0.4)), head_t, 10, 22),
            (f0 + 38, mz - dirn * 0.9 + left(yb) * 0.6 + Vector((0, 0, 0.15)), mz + dirn * 0.3, -6, 45),        # zoom on the barrel
            (fire, mz - dirn * 0.6 + left(yb) * 0.55 + Vector((0, 0, 0.12)), mz + dirn * 0.4, 4, 50),
            (fire + 10, mz - dirn * 1.0 + left(yb) * 0.9 + Vector((0, 0, 0.4)), head_t, -12, 30),
            (f1, head_t + Vector((-1.4, -1.8, 0.2)), head_t, 6, 28)]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(fire, 1.0)], amp=0.04, decay=4), seed=21)
    return s

def build_E():
    """Slow motion: the bullet skims Henry's cheek (tiny scratch, no blood), his hat flies off, the camera
    follows the bullet into the trunk: bark splinters, the bullet buried in the wood (macro)."""
    f0, f1 = SHOTS['E']
    s = base_scene(f0, f1)
    yard()
    h = chars.make_henry('henry')
    yh = yaw_to(H_POS, B_STOP)
    graze = f0 + 22; hit = f0 + 61
    for f in range(f0, f1 + 1):
        kit.stand(h, H_POS, yh, stance=0.12)
        flinch = smooth((f - graze) / 8.0)
        kit.arms_hang(h, yh, swingL=0.7, swingR=0.7, curl=0.3, elbow=1.2, spread=0.35)
        h.look(fwd(yh) + left(yh) * (-0.35 * flinch) + Vector((0, 0, 0.05 * flinch)), w_neck=0.5)
        h.commit(f)
    h.finalize()
    s.frame_set(f0); h.sync(f0)
    sc = scratch(h, 'scratch')
    if sc: kit.keyed_visibility(sc, [(graze + 1, 100000)])
    # bullet path: from the brother's muzzle height past the left cheek into the trunk
    s.frame_set(graze); bpy.context.view_layer.update(); h.sync(graze)
    head = h.root.matrix_world @ h.P('head') + Vector((0, 0, 0.06))
    Lh = left(yh)
    cheek_pass = head + Lh * 0.095 + fwd(yh) * 0.03
    start = B_STOP + Vector((0, 0, 1.55))
    end = HIT
    bul = bullet_obj('bullet')
    path_dir = (end - cheek_pass).normalized()
    def bpos(f):
        if f <= graze: return cheek_pass + (cheek_pass - start).normalized() * (0.022 * (f - graze))
        if f <= hit: return cheek_pass.lerp(end + path_dir * 0.004, (f - graze) / (hit - graze))
        return end + path_dir * 0.008       # buried, only the base shows
    rot0 = path_dir.to_track_quat('-Y', 'Z')
    for f in range(f0 - 1, f1 + 2):
        bul.location = bpos(f); bul.keyframe_insert('location', frame=f)
        bul.rotation_mode = 'QUATERNION'
        bul.rotation_quaternion = rot0 @ Quaternion(Vector((0, -1, 0)), 0.05 * min(f, hit)); bul.keyframe_insert('rotation_quaternion', frame=f)
    lib.linear_keys(bul)
    trail = heat_trail('trail', length=0.5); trail.parent = bul
    kit.keyed_visibility(trail, [(f0, hit - 1)])
    # hat flies off at the graze, tumbling backwards
    hat = h.hat
    s.frame_set(graze); bpy.context.view_layer.update()
    hat = kit.swap_to_free_copy(hat, graze)
    p0 = hat.location.copy(); r0 = hat.rotation_euler.copy()
    hat.keyframe_insert('location', frame=graze); hat.keyframe_insert('rotation_euler', frame=graze)
    v = path_dir * 0.8 + Vector((0, 0, 2.6)); p = p0.copy(); r = Vector(r0[:])
    for k in range(1, f1 - graze + 1):
        dt = 0.35 / FPS
        if p.z > 0.07:
            p = p + (Vector((0, 0, v.z)) if k <= 5 else v) * dt; v.z -= 9.81 * dt * 0.5
            if k > 5: r = r + Vector((2.2, 0.8, 1.4)) * dt * 6        # straight up off the head first, then tumble
            if p.z <= 0.07: p.z = 0.065; r = Vector((0.0, 0.0, r.z))        # lands flat on its brim
        hat.location = p; hat.rotation_euler = r
        hat.keyframe_insert('location', frame=graze + k); hat.keyframe_insert('rotation_euler', frame=graze + k)
    # bark splinters at the hit (slow motion)
    n_out = (end - sets.TREE); n_out.z = 0; n_out.normalize()
    chips('bark', end - path_dir * 0.01, n_out, hit, n=36, speed=2.4, size=0.02, seed=3, col=(0.18, 0.11, 0.07), life=f1 - hit, slow=0.35)
    puff('bark_dust', end - path_dir * 0.03, hit, life=36, r1=0.25, col=(0.5, 0.4, 0.3), drift=n_out * 0.2, density=3)
    ev('whoosh_slow', f0); ev('whoosh_fast', graze); ev('bark_crack', hit)
    cam = shot_camera(35)
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = bul; cam.data.dof.aperture_fstop = 3.5
    keys = [(f0, bpos(f0) + Vector((0.2, -0.8, 0.15)) + Lh * 0.3, bpos(f0), -8, 40),
            (graze - 6, head + Lh * 0.55 + fwd(yh) * 0.5, cheek_pass, 6, 35),
            (graze + 4, cheek_pass + Lh * 0.45 - path_dir * 0.4 + Vector((0, 0, 0.1)), cheek_pass + path_dir * 0.2, -10, 32),
            (graze + 18, bpos(graze + 18) + Lh * 0.35 - path_dir * 0.35, bpos(graze + 18), 12, 40),
            (hit - 8, bpos(hit - 8) + Lh * 0.25 - path_dir * 0.3 + Vector((0, 0, 0.06)), bpos(hit - 8), -6, 50),
            (hit + 6, end + n_out * 0.32 + Lh * 0.2 + Vector((0, 0, 0.05)), end, 8, 75),
            (f1, end + n_out * 0.16 + Lh * 0.05 + Vector((0, 0, 0.02)), end, 0, 100)]       # macro close-up
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(hit, 0.8)], amp=0.01, decay=4), seed=22)
    return s

def build_F():
    """Henry survived: hand on his chest, breathing out, touching his cheek. Camera rises."""
    f0, f1 = SHOTS['F']
    s = base_scene(f0, f1)
    yard()
    h = chars.make_henry('henry'); h.map['jaw'] = 'n108'
    yh = yaw_to(H_POS, B_STOP)
    sc = None
    F, Lt = fwd(yh), left(yh)
    for f in range(f0, f1 + 1):
        breath = math.sin((f - f0) / 32.0 * math.pi)
        kit.stand(h, H_POS, yh, stance=0.12, pitch=0.08 * breath)
        chest = h.P('chest')
        h.arm_ik('R', chest + F * 0.13 - Lt * 0.03 + Vector((0, 0, -0.06)), -Lt * 0.8 + Vector((0, 0, -0.6)))
        h.hand('R', Lt * 1.0 + Vector((0, 0, 0.3)), -F)
        h.curl('R', 0.25, thumb=0.2)
        u = smooth((f - (f0 + 8)) / 10.0)
        cheek = h.P('head') + Lt * 0.07 + F * 0.07 + Vector((0, 0, 0.02))
        hang = h.P('hips') + Lt * 0.24
        h.arm_ik('L', hang.lerp(cheek - F * 0.02 - Vector((0, 0, 0.08)), u), Lt * 0.8 + Vector((0, 0, -0.6)))
        h.hand('L', (Vector((0, 0, -1)).lerp(Vector((0, 0, 1)), u)).normalized(), (Lt * -1).lerp(-Lt + F * 0.0, u))
        h.curl('L', 0.3, thumb=0.2)
        h.look(F + Vector((0, 0, -0.15 + 0.1 * breath)), w_neck=0.5)
        h.rot('jaw', Quaternion(Lt, 0.12 * max(0.0, breath)))
        h.commit(f)
    h.finalize()
    s.frame_set(f0); h.sync(f0)
    sc = scratch(h, 'scratch')
    head = H_POS + Vector((0, 0, 1.65))
    cam = shot_camera(32)
    keys = [(f0, head + F * 1.4 + Lt * 0.6 + Vector((0, 0, -0.6)), head + Vector((0, 0, -0.15)), -6, 30),
            (f0 + 12, head + F * 1.2 + Lt * 0.2 + Vector((0, 0, -0.2)), head, 4, 32),
            (f0 + 22, head + F * 1.2 - Lt * 0.3 + Vector((0, 0, 0.2)), head, -4, 34),
            (f1, head + F * 1.3 - Lt * 0.6 + Vector((0, 0, 0.6)), head + Vector((0, 0, -0.1)), 3, 30)]
    kit.cam_keys(cam, f0, f1, keys, seed=23)
    ev('breath', f0 + 6)
    return s

OLD_SPOT = sets.TREE + Vector((-1.25, -0.55, 0.0))     # old Henry in front of the trunk (facing it)

def build_G():
    """Twenty years later: old Henry walks up to the same big tree, looks up at it, hands on hips."""
    f0, f1 = SHOTS['G']
    s = base_scene(f0, f1)
    yard()
    h = chars.make_henry('oldhenry', old=True)
    start = sets.TREE + Vector((-6.2, -3.0, 0.0))
    d = OLD_SPOT - start; yw = yaw_to(start, sets.TREE)
    n = 7; stride = d.length / (n - 0.5)
    pl = kit.steps_line(start, d, n, stride, f0 - 2, 7, stance=0.11)
    arrive = f0 - 2 + 7 * (n + 1)
    steps = []
    def upper(a, f, yaw, sw):
        u = smooth((f - arrive) / 10.0)
        if u <= 0:
            kit.arms_hang(a, yaw, swingL=-sw, swingR=sw, curl=0.4); return
        F, Lt = fwd(yaw), left(yaw)
        for sd, sg in (('L', 1), ('R', -1)):
            hip = a.P('hips') + Lt * sg * 0.21 + Vector((0, 0, 0.03))
            hang = a.P('hips') + Lt * sg * 0.25 + Vector((0, 0, -0.18))
            a.arm_ik(sd, hang.lerp(hip, u), Lt * sg * 1.0 - F * 0.6)
            a.hand(sd, (Vector((0, 0, -1)) + F * 0.6).normalized(), -Lt * sg)
            a.curl(sd, 0.5, thumb=0.3)
    up_look = lambda f: fwd(yw) + Vector((0, 0, 0.05 + 0.9 * smooth((f - arrive + 6) / 14.0)))
    kit.gait(h, pl, f0, f1, swing=7, lift=0.08, yaw_fn=lambda f: yw, pitch=0.1, arm_amp=0.4, upper=upper, sound=steps, look=up_look)
    h.finalize()
    for f in steps: ev('step_dirt', f)
    cam = shot_camera(28)
    def HP_(f):
        h.sync(f); return h.P('chest')
    Lt = left(yw); F = fwd(yw)
    keys = [(f0, HP_(f0) + Lt * 1.8 + F * 0.4 + Vector((0, 0, 0.1)), HP_(f0), -8, 26),
            (f0 + 14, HP_(f0 + 14) + Lt * 1.6 - F * 0.4 + Vector((0, 0, -0.5)), HP_(f0 + 14), 8, 24),
            (f0 + 28, HP_(f0 + 28) + Lt * 1.7 + F * 0.9 + Vector((0, 0, 0.4)), HP_(f0 + 28), -10, 26),
            (f0 + 42, HP_(f0 + 42) + Lt * 1.2 + F * 1.6 + Vector((0, 0, -0.4)), HP_(f0 + 42), 10, 24),
            (f0 + 56, HP_(f0 + 56) - F * 1.8 + Lt * 0.5 + Vector((0, 0, -0.7)), sets.TREE + Vector((0, 0, 4.5)), -12, 18),   # look up with him
            (f1, HP_(f1) - F * 2.2 - Lt * 0.6 + Vector((0, 0, -0.8)), sets.TREE + Vector((0, 0, 6.0)), 8, 16)]
    kit.cam_keys(cam, f0, f1, keys, seed=31)
    return s

def build_H():
    """It was too big to cut down: two axe swings barely chip the trunk; then he wedges a dynamite bundle at
    the base and lights the fuse with a match; the fuse sparks. Camera pushes in on the fuse."""
    f0, f1 = SHOTS['H']
    s = base_scene(f0, f1)
    yard()
    h = chars.make_henry('oldhenry', old=True)
    ax = chars.axe('axe'); dyn = chars.dynamite('dynamite')
    yw = yaw_to(OLD_SPOT, sets.TREE)
    F, Lt = fwd(yw), left(yw)
    pos = sets.TREE - F * 1.05
    swings = [f0 + 12, f0 + 30]                # impact frames
    crouch0 = f0 + 44                          # 26.85 s: switch to the dynamite
    light_f = f0 + 70
    base_pt = sets.TREE - F * (sets.TREE_R * 1.35) + Vector((0, 0, 0.0))
    for f in range(f0, f1 + 1):
        if f < crouch0:
            kit.stand(h, pos, yw, stance=0.16, foot_fwd=(0.12, -0.08))
            # axe: both hands on the handle; wind up over the right shoulder, strike the trunk at ~1 m
            ph = 0.0
            for sw in swings:
                if sw - 10 <= f <= sw + 4: ph = (f - (sw - 10)) / 10.0
            back = 1.0 - smooth(min(1.0, ph))
            chest = h.P('chest')
            grip_hi = chest + F * (0.42 - 0.35 * back) - Lt * (0.15 + 0.25 * back) + Vector((0, 0, -0.1 + 0.55 * back))
            grip_lo = grip_hi - (F * (0.9 - 0.7 * back) + Vector((0, 0, 0.55 * back - 0.25))).normalized() * 0.32
            h.arm_ik('R', grip_hi, -Lt * 0.8 + Vector((0, 0, -0.5)))
            h.arm_ik('L', grip_lo, Lt * 0.6 + Vector((0, 0, -0.6)))
            hd = (grip_hi - grip_lo).normalized()
            fdir = hd.cross(Lt).normalized()
            if fdir.length < 1e-6: fdir = Vector((0, 0, -1))
            h.hand('R', fdir, -fdir.cross(hd)); h.hand('L', fdir, fdir.cross(hd))
            h.curl('R', 1.35, thumb=0.9); h.curl('L', 1.35, thumb=0.9)
            h.look(F + Vector((0, 0, -0.25)))
        else:
            # crouch at the base: knees bent, right hand places the bundle, then strikes a match
            u = smooth((f - crouch0) / 8.0)
            hz = h.hip_h * (1 - 0.42 * u)
            h.reset(); h.place(pos + Vector((0, 0, hz)), yw, 0.35 * u)
            for sd, sg in (('L', 1), ('R', -1)):
                ank = pos + Lt * sg * 0.17 + F * (0.05 if sd == 'L' else -0.15); ank.z = h.ankle_h[sd] + 0.012
                h.leg(sd, ank, F, knee_dir=F + Lt * sg * 0.3)
            reach = base_pt + Vector((0, 0, 0.14)) - F * 0.06
            h.arm_ik('R', reach - Lt * 0.02, -Lt * 0.8 + Vector((0, 0, -0.4)))
            h.hand('R', (F + Vector((0, 0, -0.4))).normalized(), Lt)
            h.curl('R', 1.0, thumb=0.7)
            match_pt = base_pt + Vector((0, 0, 0.32)) - F * 0.12 + Lt * 0.08
            h.arm_ik('L', match_pt, Lt * 0.8 + Vector((0, 0, -0.5)))
            h.hand('L', (F * 0.6 - Lt * 0.4 + Vector((0, 0, -0.3))).normalized(), -Lt)
            h.curl('L', [1.2, 1.4, 1.5, 1.5], thumb=1.0)
            h.look(F + Vector((0, 0, -0.9)))
        h.commit(f)
    h.finalize()
    # axe in the hands (parented to the right hand), dynamite placed at the base
    s.frame_set(f0); h.sync(f0)
    kit.place_in_hand(h, 'R', ax, grip_axis_local=Vector((0, 0, 1)), aim_local=Vector((0, -1, 0)), palm_off=0.02, along=0.0)
    kit.keyed_visibility_tree = None
    for o in [ax] + list(ax.children): kit.keyed_visibility(o, [(f0, crouch0 - 1)])
    dyn.location = base_pt - F * 0.03; dyn.rotation_euler = (0.25, 0, yw)
    kit.keyed_visibility(dyn, [(crouch0 + 10, 100000)])
    for o in dyn.children: kit.keyed_visibility(o, [(crouch0 + 10, 100000)])
    # chips from the axe hits
    for i, sw in enumerate(swings):
        p = sets.TREE - F * sets.TREE_R + Vector((0, 0, 1.05))
        chips(f'axechips{i}', p, -F, sw, n=8, speed=2.0, size=0.012, seed=10 + i, col=(0.5, 0.35, 0.2), life=f1 - sw)
        ev('axe', sw)
    # match flame and fuse sparks
    s.frame_set(light_f); bpy.context.view_layer.update()
    tip = dyn.matrix_world @ Vector(dyn['fuse_tip'])
    flame = lib.sphere('match_flame', 0.012, tip + Vector((0, 0, 0.012)), lib.emission_mat('flame', (1.0, 0.6, 0.2), 30), seg=10)
    flame.scale = (0.7, 0.7, 1.6); kit.keyed_visibility(flame, [(light_f - 6, light_f + 2)])
    spark = lib.light('spark', 'POINT', tip, 0.0, col=(1.0, 0.65, 0.3), size=0.02)
    rng = random.Random(4)
    spark.data.energy = 0; spark.data.keyframe_insert('energy', frame=f0); spark.data.keyframe_insert('energy', frame=light_f - 7)
    for f in range(light_f - 6, f1 + 1):
        spark.data.energy = (1.0 if f < light_f else 2.5 + 2.0 * rng.random()); spark.data.keyframe_insert('energy', frame=f)
    sp = []
    for i in range(14):
        o = lib.sphere(f'spark{i}', 0.003, tip, lib.emission_mat(f'spk{i}', (1.0, 0.8, 0.4), 60), seg=6)
        kit.keyed_visibility(o, [(light_f, 100000)])
        for f in range(light_f, f1 + 1):
            k = (f + i * 3) % 7
            v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.2, 1.4))).normalized() * 0.012 * k
            o.location = tip + v; o.keyframe_insert('location', frame=f)
        sp.append(o)
    ev('match', light_f - 6); ev('fuse', light_f)
    cam = shot_camera(28)
    chest = pos + Vector((0, 0, 1.35))
    keys = [(f0, chest - Lt * 1.6 + F * 0.4 + Vector((0, 0, 0.2)), sets.TREE + Vector((0, 0, 1.0)) - F * 0.5, -10, 24),
            (swings[0], chest - Lt * 1.3 - F * 0.3 + Vector((0, 0, -0.3)), sets.TREE - F * 0.5 + Vector((0, 0, 1.0)), 8, 28),
            (swings[0] + 9, chest - F * 2.0 + Vector((0, 0, 0.5)), sets.TREE - F * 0.5 + Vector((0, 0, 1.0)), 0, 26),        # round behind him, not through him
            (swings[1] - 6, chest - Lt * 1.3 - F * 1.0 + Vector((0, 0, 0.4)), sets.TREE - F * 0.5 + Vector((0, 0, 1.0)), -12, 26),
            (swings[1] + 4, sets.TREE - F * 0.9 - Lt * 1.6 + Vector((0, 0, 1.3)), sets.TREE - F * sets.TREE_R + Vector((0, 0, 1.05)), 6, 40),
            (crouch0 + 6, base_pt + Lt * 1.6 - F * 0.1 + Vector((0, 0, 0.8)), base_pt + Vector((0, 0, 0.3)), -8, 26),
            (light_f, tip + Lt * 0.95 - F * 0.05 + Vector((0, 0, 0.3)), tip, 10, 35),
            (f1, tip + Lt * 0.38 + F * 0.02 + Vector((0, 0, 0.1)), tip, -4, 50)]       # push in on the fuse
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(swings[0], 0.6), (swings[1], 0.6)], amp=0.02, decay=4), seed=32)
    return s

def build_I():
    """The blast blows the old bullet out of the trunk (x-ray view), it flies straight into Henry's head:
    3-frame white flash; Henry falls backwards into the dust. No blood."""
    f0, f1 = SHOTS['I']
    s = base_scene(f0, f1)
    farm = yard()
    trunk, crown = farm['tree']
    h = chars.make_henry('oldhenry', old=True)
    yw = yaw_to(OLD_SPOT, sets.TREE)
    F, Lt = fwd(yw), left(yw)
    stand_pos = sets.TREE - F * 4.2 - Lt * 0.4          # he backed away from the fuse
    blast = f0 + 6; xray0, xray1 = f0 + 14, f0 + 44; impact = f0 + 89
    yh = yaw_to(stand_pos, sets.TREE)
    for f in range(f0, f1 + 1):
        if f < impact:
            kit.stand(h, stand_pos, yh, stance=0.13)
            u = smooth((f - blast) / 6.0)
            kit.arms_hang(h, yh, swingL=0.5 * u, swingR=0.5 * u, curl=0.3, elbow=0.4 + 0.9 * u, spread=0.2 + 0.25 * u)
            h.look(fwd(yh) + Vector((0, 0, 0.1)))
        else:
            # falls backwards: pivot about the heels
            u = smooth((f - impact) / 14.0)
            ang = 1.45 * u
            h.reset()
            back = -fwd(yh)
            hip = stand_pos + back * (math.sin(ang) * h.hip_h * 0.95) + Vector((0, 0, max(0.16, h.hip_h * math.cos(ang))))
            h.place(hip, yh, -ang)
            for sd, sg in (('L', 1), ('R', -1)):
                ank = stand_pos + left(yh) * sg * 0.13 + back * 0.05 * u; ank.z = h.ankle_h[sd] + 0.012
                h.leg(sd, ank, fwd(yh))
            Fw, Lw = fwd(yh), left(yh)
            for sd, sg in (('L', 1), ('R', -1)):
                d1 = (Vector((0, 0, -1)) * (1 - u) + (Lw * sg * 0.85 - Fw * 0.5) * u).normalized()
                h.aim(sd + 'arm', sd + 'fore', d1); h.aim(sd + 'fore', sd + 'hand', (d1 - Fw * 0.3 * u).normalized())
                h.curl(sd, 0.3, thumb=0.2)
            h.look(fwd(yh) + Vector((0, 0, 1.0 * u)))
        h.commit(f)
    h.finalize()
    kit.ground_fix(h, range(impact, f1 + 1))
    hat = h.hat
    # dynamite at the base until the blast
    dyn = chars.dynamite('dynamite')
    base_pt = sets.TREE - F * (sets.TREE_R * 1.35)
    dyn.location = base_pt - F * 0.03; dyn.rotation_euler = (0.25, 0, yw)
    for o in [dyn] + list(dyn.children): kit.keyed_visibility(o, [(f0, blast - 1)])
    # fireball + dust/smoke + wood chips (slow motion)
    fb = lib.sphere('fireball', 1.0, base_pt + Vector((0, 0, 0.3)), lib.emission_mat('fire', (1.0, 0.42, 0.08), 6), seg=24)
    fb.color = (1, 1, 1, 1)
    for ff, sc in ((blast - 1, 0.01), (blast, 0.3), (blast + 5, 0.9), (blast + 10, 1.0), (blast + 16, 0.01)):
        fb.scale = (sc, sc, sc * 0.8); fb.keyframe_insert('scale', frame=ff)
    L = lib.light('blast_light', 'POINT', base_pt + Vector((0, 0, 0.5)), 0.0, col=(1.0, 0.6, 0.3), size=0.5)
    for ff, e in ((blast - 1, 0), (blast, 60000), (blast + 10, 20000), (blast + 24, 0)):
        L.data.energy = e; L.data.keyframe_insert('energy', frame=ff)
    for i in range(6):
        a_ = 2 * math.pi * i / 6
        puff(f'dust{i}', base_pt + Vector((math.cos(a_) * 0.4, math.sin(a_) * 0.4, 0.3)), blast + i, life=min(50, f1 - blast), r1=2.4 + i * 0.3,
             col=(0.62, 0.52, 0.4), drift=Vector((math.cos(a_) * 2, math.sin(a_) * 2, 1.2)), density=1.2)
    chips('blastchips', base_pt + Vector((0, 0, 0.3)), -F + Vector((0, 0, 0.6)), blast, n=60, speed=6.0, size=0.05, seed=7,
          col=(0.45, 0.3, 0.16), life=f1 - blast, slow=0.4)
    # x-ray: the trunk turns translucent blue for a moment, showing the old bullet inside being blasted loose
    xm = bpy.data.materials.new('xray'); xm.use_nodes = True
    nt = xm.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.3, 0.7, 1.0, 1)
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    em.inputs[1].default_value = 2.5
    nt.links.new(lw.outputs['Facing'], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o_.inputs[0])
    xt = bpy.data.objects.new('trunk_xray', trunk.data.copy()); lib.link(xt); xt.location = trunk.location
    xt.data.materials.clear(); xt.data.materials.append(xm)
    kit.keyed_visibility(xt, [(xray0, xray1)])
    kit.keyed_visibility(trunk, [(f0, xray0 - 1), (xray1 + 1, f1 + 10)])
    # the old bullet: buried at HIT, blasted loose, flies to Henry's head
    s.frame_set(impact); bpy.context.view_layer.update(); h.sync(impact)
    head_hit = h.root.matrix_world @ h.P('head') + Vector((0, 0, 0.05))
    bul = bullet_obj('old_bullet')
    dirn = (head_hit - HIT).normalized()
    loose = xray0 + 12
    def bp(f):
        if f <= loose: return HIT + (HIT - sets.TREE).normalized() * 0.0 - dirn * 0.012
        return HIT.lerp(head_hit, min(1.0, (f - loose) / (impact - loose)))
    rot = dirn.to_track_quat('-Y', 'Z')
    for f in range(f0 - 1, impact + 1):
        bul.location = bp(f); bul.keyframe_insert('location', frame=f)
        bul.rotation_mode = 'QUATERNION'; bul.rotation_quaternion = rot @ Quaternion(Vector((0, -1, 0)), 0.08 * f); bul.keyframe_insert('rotation_quaternion', frame=f)
    kit.keyed_visibility(bul, [(xray0, impact)])
    trail = heat_trail('trail2', length=0.6); trail.parent = bul
    kit.keyed_visibility(trail, [(loose, impact - 9)])         # trail off before it reaches the camera side
    puff('fall_dust', stand_pos - fwd(yh) * 1.2 + Vector((0, 0, 0.1)), impact + 12, life=f1 - impact - 12, r1=1.2, col=(0.6, 0.5, 0.38), drift=Vector((0, 0, 0.3)), density=3)
    # hat falls off as he falls
    s.frame_set(impact); bpy.context.view_layer.update()
    hat = kit.swap_to_free_copy(hat, impact); c0 = hat.location.copy()
    hat.keyframe_insert('location', frame=impact); hat.keyframe_insert('rotation_euler', frame=impact)
    land = stand_pos - fwd(yh) * 0.4 + left(yh) * 0.55 + Vector((0, 0, 0.06))
    hat.location = c0 + Vector((0, 0, 0.25)) - fwd(yh) * 0.2; hat.rotation_euler = (0.6, 0.3, 0.4); hat.keyframe_insert('location', frame=impact + 6); hat.keyframe_insert('rotation_euler', frame=impact + 6)
    hat.location = land; hat.rotation_euler = (0, 0, 0.9); hat.keyframe_insert('location', frame=impact + 16); hat.keyframe_insert('rotation_euler', frame=impact + 16)
    ev('explosion', blast); ev('whoosh_slow', loose); ev('impact', impact); ev('thump', impact + 14)
    cam = shot_camera(24)
    tree_mid = sets.TREE + Vector((0, 0, 1.5))
    keys = [(f0, tree_mid - F * 7.5 - Lt * 3.0 + Vector((0, 0, 0.2)), tree_mid, -6, 22),
            (blast + 4, tree_mid - F * 6.0 - Lt * 4.0 + Vector((0, 0, 1.4)), base_pt + Vector((0, 0, 0.8)), 14, 20),
            (xray0, HIT - F * 1.2 - Lt * 0.9 + Vector((0, 0, 0.1)), HIT, -8, 35),
            (loose, HIT - F * 0.7 - Lt * 0.5, HIT, 6, 50),
            (loose + 12, bp(loose + 12) - dirn * 0.6 + Lt * 0.35 + Vector((0, 0, 0.1)), bp(loose + 12), -10, 40),
            (impact - 10, bp(impact - 10) - dirn * 0.5 - Lt * 0.3 + Vector((0, 0, 0.05)), bp(impact - 10), 8, 40),
            (impact, head_hit - fwd(yh) * -1.6 + left(yh) * 1.2 + Vector((0, 0, -0.2)), head_hit, -6, 30),
            (f1, stand_pos + left(yh) * 2.4 - fwd(yh) * 1.0 + Vector((0, 0, 1.0)), stand_pos - fwd(yh) * 1.0 + Vector((0, 0, 0.2)), 4, 26)]
    kit.cam_keys(cam, f0, f1, keys, shake=kit.beat_shake([(blast, 1.2), (impact, 1.0)], amp=0.06, decay=6), seed=33)
    return s

def build_J():
    """Smoke drifting over the yard; slow push-in on the old bullet lying in the dirt next to Henry's fallen
    hat. Camera keeps moving 1.5 s after the voice ends."""
    f0, f1 = SHOTS['J']
    s = base_scene(f0, f1)
    yard()
    yw = yaw_to(OLD_SPOT, sets.TREE)
    F, Lt = fwd(yw), left(yw)
    stand_pos = sets.TREE - F * 4.2 - Lt * 0.4
    yh = yaw_to(stand_pos, sets.TREE)
    spot = stand_pos - fwd(yh) * 0.1 + left(yh) * 0.25
    hat = kit.fitted_hat if False else None
    # fallen hat (a fresh hat mesh built from the old Henry model, then the model is removed)
    h = chars.make_henry('oldhenry_tmp', old=True)
    hat = h.hat; kit.detach(hat)
    for o in list(h.objs) + [h.root]:
        if o.name in bpy.data.objects and o is not hat: bpy.data.objects.remove(o)
    for o in list(bpy.data.objects):
        if o.name.startswith('oldhenry_tmp_moustache'): bpy.data.objects.remove(o)
    hat.location = spot + Vector((-0.42, 0.36, 0.0)); hat.rotation_euler = (0, 0, 0.9)      # behind the bullet as seen by the camera
    bpy.context.view_layer.update()
    lowz = min((hat.matrix_world @ Vector(c)).z for c in hat.bound_box)
    hat.location.z -= lowz - 0.001
    bul = bullet_obj('old_bullet')
    bul.rotation_euler = (0, 0, 0.7); bul.location = spot + Vector((0, 0, 0.0062 * 1.6))       # lying on its side
    for i in range(5):
        puff(f'smoke{i}', spot + Vector((i * 1.2 - 2, 2.5, 0.5)), f0 - 10 + i * 8, life=f1 - f0 + 20, r1=3.5, col=(0.62, 0.56, 0.48),
             drift=Vector((3.0, -1.0, 0.8)), density=1.6)
    cam = shot_camera(35)
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = bul; cam.data.dof.aperture_fstop = 2.8
    keys = [(f0, spot + Vector((1.6, -1.6, 0.8)), spot + Vector((0, 0, 0.05)), -6, 30),
            (f0 + 40, spot + Vector((0.8, -0.9, 0.35)), spot + Vector((0, 0, 0.02)), 4, 40),
            (f0 + 80, spot + Vector((0.32, -0.42, 0.14)), spot + Vector((0, 0, 0.01)), -3, 60),
            (f1, spot + Vector((0.12, -0.24, 0.07)), spot, 2, 80)]
    kit.cam_keys(cam, f0, f1, keys, seed=34)
    ev('wind_soft', f0)
    return s

BUILDERS.update({'D': build_D, 'E': build_E, 'F': build_F, 'G': build_G, 'H': build_H, 'I': build_I, 'J': build_J})
