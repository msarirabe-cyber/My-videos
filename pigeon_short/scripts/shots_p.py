"""pigeon_short - the whole video as one continuous camera (two worlds: the living room, and the TV programme's world,
joined by short dissolves exactly where the camera passes through the TV screen).
usage: shots_p.py -- LOOK OUT F0 F1 [STEP]     LOOK = clean (540x960, DOF) | ps1 (270x480 -> 15-bit dither -> 540x960)
Beats = Whisper word times (pigeon_words.json). Source 24 fps; the finished video plays at 1.2x (assemble.sh)."""
import sys, os, json, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.object_utils import world_to_camera_view
import set_p, ps1

VID = set_p.VID; FPS = 24
WORDS = json.load(open(os.path.join(VID, 'pigeon_words.json')))
def tw(word, k=0, end=False):
    hits = [w for w in WORDS if w[2].strip('.,?!').lower() == word.lower()]; return hits[k][1 if end else 0]
def fr(t): return int(round(t * FPS)) + 1
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def eo(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3            # ease-out: starts fast, lands soft (CLAUDE.md 13.1)
def eio(u): u = max(0.0, min(1.0, u)); return u * u * u * (u * (6 * u - 15) + 10)

# ---------------------------------------------------------------- beats (source frames)
F_VIDEO = fr(tw('video')); F_PICT = fr(tw('pictures')); F_THIS = fr(tw('this')); F_VIDEO2 = fr(tw('video', 1))
F_24 = fr(tw('24')); F_SLIDE = fr(tw('video', 2)); F_STILL = fr(tw('still')); F_WHICH = fr(tw('which')); F_BUT = fr(tw('but')); F_END = fr(tw('pictures', 1, end=True) + 0.85)
IN0, IN1 = 96, 104            # dissolve INTO the TV world (room camera fills the screen)
OUT0, OUT1 = 160, 168         # dissolve back OUT to the room
def world(f):
    """which world(s) frame f shows: ('room',), ('ball',) or ('mix', a) with a = weight of the ball world"""
    if f < IN0 or f > OUT1: return ('room',)
    if IN1 <= f <= OUT0: return ('ball',)
    a = (f - IN0) / (IN1 - IN0) if f <= IN1 else 1 - (f - OUT0) / (OUT1 - OUT0)
    return ('mix', ss(a))

# ---------------------------------------------------------------- the TV programme (24 pictures, ping-pong playback)
TV_N = 24; X0, X1 = -3.2, 3.2
def play_frames(f):
    """how many programme frames have played by frame f: playing at 24 fps, frozen from 'pictures' until 'video' (2nd)"""
    start = 9.0
    if f < F_PICT: return start + (f - 1)
    if f < F_VIDEO2: return start + (F_PICT - 1)
    return start + (F_PICT - 1) + (f - F_VIDEO2)
def tv_param(f):
    q = play_frames(f) % (2 * (TV_N - 1)); i = q if q <= TV_N - 1 else 2 * (TV_N - 1) - q
    return i / (TV_N - 1)                       # 0..1 along the programme
def tv_index(f): return int(round(tv_param(f if f < F_SLIDE else F_SLIDE + (f - F_SLIDE) // 6 * 6) * (TV_N - 1))) + 1
def tv_dark(f): return f >= F_SLIDE and (f - F_SLIDE) % 6 == 0     # slideshow: each still held 6 frames, a short dark blink between
def ball_xyz(t): return Vector((X0 + (X1 - X0) * t, 4.0, 0.5 + 1.2 * abs(math.sin(t * 3 * math.pi))))

# ---------------------------------------------------------------- the room
def build_room(look):
    sc = bpy.context.scene; sc.name = 'ROOM'; sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 16
    sc.render.fps = FPS
    room = set_p.room(); tv_root, tv_meshes, scr = set_p.retro_tv()
    tvimgs = [bpy.data.images.load(f'{VID}/textures/tv/tv_{i:04d}.png') for i in range(1, TV_N + 1)]
    tvnode = set_p.tv_screen(scr, tvimgs[0])
    rig, body = set_p.pigeon()
    rig.animation_data.action = None                              # our own keys (below) instead of the model's idle clip
    if body.data.shape_keys.animation_data: body.data.shape_keys.animation_data.action = None
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    L = set_p.lights(rig)
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.01; cam.data.dof.aperture_fstop = 4.0
    if look == 'ps1':
        objs = [o for o in bpy.data.objects if o.type == 'MESH']
        ps1.textures([o for o in objs if o not in (body, scr)], 128); ps1.textures([body], 512)
        ps1.wobble([o for o in objs if o is not body], 0.004)
        for n in scr.active_material.node_tree.nodes:
            if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
    bpy.context.view_layer.update()
    lo, hi = set_p.bbox([scr]); scr_c = (lo + hi) / 2; scr_h = hi.z - lo.z
    emit = scr.active_material.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    return dict(emit=emit, sc=sc, cam=cam, rig=rig, body=body, scr=scr, scr_c=scr_c, scr_h=scr_h, scr_front=hi.y, tvnode=tvnode, tvimgs=tvimgs,
                tv_meshes=tv_meshes, lights=L)

# ---- pigeon acting (hand-keyed: no mocap exists for birds). Bird head moves are quick snaps (5-6 frames) then holds.
def bone_axis(rig, pb, axis_world):
    m = (rig.matrix_world @ pb.bone.matrix_local).to_3x3().normalized()
    return (m.inverted() @ axis_world).normalized()
HEAD_KEYS = [   # frame, roll (deg, + = tilts its head to its right), yaw (deg, + = turns head to its left), nod (deg, + = beak down)
    (1, 22, 0, 0), (7, 24, 0, 0),           # already staring at the TV with its head cocked (frame 1 = the moment is happening)
    (28, 24, 0, 0), (33, 6, -42, 0),        # turns one eye to the screen (pigeons look with one eye) as the camera swings behind it
    (F_PICT - 1, 6, -42, 0), (F_PICT + 5, -20, -10, 4),     # "pictures": snaps its head the other way - puzzled
    (F_PICT + 30, -20, -10, 4), (F_PICT + 36, 14, -30, 0),
    (150, 14, -30, 0), (156, 20, -8, -4), (236, 20, -8, -4),
    (241, 4, 15, 0), (300, 4, 15, 0), (305, 10, 0, 0),       # shot 6: turns its eye toward the camera dive; shot 7: back to the TV
    (F_STILL - 4, 10, 0, 0), (F_STILL + 2, -26, 12, 3), (430, -26, 12, 3),   # shot 8: the big puzzled head tilt at the end
]
BLINKS = [16, 70, 128, 186, 252, 330, 396]
BOBS = [279, 291]          # "twice as fast": two quick pigeon head-bobs (thrust forward 3 frames, hold 2, back 4)
def thrust(f):
    v = 0.0
    for b in BOBS:
        u = f - b
        if 0 <= u < 3: v = max(v, ss((u + 1) / 3))
        elif 3 <= u < 5: v = max(v, 1.0)
        elif 5 <= u < 9: v = max(v, 1 - ss((u - 4) / 4))
    return v * 14
def head_pose(f):
    for (a, ra, ya, na), (b, rb, yb, nb) in zip(HEAD_KEYS, HEAD_KEYS[1:]):
        if a <= f <= b:
            u = eio((f - a) / (b - a)); return ra + (rb - ra) * u, ya + (yb - ya) * u, na + (nb - na) * u
    return HEAD_KEYS[-1][1:]
def blink(f):
    v = 0.0
    for b in BLINKS:
        if b - 3 <= f <= b + 3: v = max(v, 1 - abs(f - b) / 3.0)
    return v
def pose_pigeon(R, f):
    rig = R['rig']; pbs = rig.pose.bones
    roll, yaw, nod = head_pose(f)
    beak = Vector((0, -1, 0)); up = Vector((0, 0, 1)); side = Vector((1, 0, 0))
    def rot(name, ang_r, ang_y, ang_n, w):
        pb = pbs[name]
        q = Quaternion(bone_axis(rig, pb, up), math.radians(ang_y * w)) @ Quaternion(bone_axis(rig, pb, beak), math.radians(ang_r * w)) \
            @ Quaternion(bone_axis(rig, pb, side), math.radians(-ang_n * w))
        pb.rotation_quaternion = q
    th = thrust(f)       # bob: lower neck leans forward, top of the neck counter-rotates so the head stays level
    rot('Chicken_Neck_01_01SHJnt', roll, yaw, nod + th, 0.25); rot('Chicken_Neck_01_02SHJnt', roll, yaw, nod + th, 0.35); rot('Chicken_Neck_01_03SHJnt', roll, yaw, nod - 1.5 * th, 0.40)
    br = 1.2 * math.sin(2 * math.pi * f / 26.0)                                     # breathing (~1 breath/s, small)
    pbs['Chicken_Chest_01_01SHJnt'].rotation_quaternion = Quaternion(bone_axis(rig, pbs['Chicken_Chest_01_01SHJnt'], side), math.radians(br))
    R['body'].data.shape_keys.key_blocks['eye blink'].value = blink(f)

# ---------------------------------------------------------------- the TV world (its own scene; same programme as the TV pictures)
TVCAM = (Vector((0, -2, 1.2)), math.radians(80))
def build_ball(look):
    s = bpy.data.scenes.new('BALL'); s.render.engine = 'BLENDER_EEVEE_NEXT'; s.eevee.taa_render_samples = 16; s.render.fps = FPS
    wd = bpy.data.worlds.new('SKY'); s.world = wd; wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs[0].default_value = (0.35, 0.6, 1.0, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    me = bpy.data.meshes.new('g'); me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new('GRASS', me); s.collection.objects.link(g)
    gm = bpy.data.materials.new('grass'); gm.use_nodes = True; nt = gm.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 40
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (0.10, 0.35, 0.06, 1); r.color_ramp.elements[1].color = (0.30, 0.65, 0.12, 1)
    nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); g.data.materials.append(gm)
    import bmesh
    bm = bpy.data.meshes.new('ball'); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=32, v_segments=16, radius=0.5); b.to_mesh(bm); b.free()
    for p in bm.polygons: p.use_smooth = True
    ball = bpy.data.objects.new('BALL', bm); s.collection.objects.link(ball)
    bmat = bpy.data.materials.new('ball'); bmat.use_nodes = True; bb = bmat.node_tree.nodes['Principled BSDF']
    bb.inputs['Base Color'].default_value = (0.85, 0.05, 0.03, 1); bb.inputs['Roughness'].default_value = 0.25; ball.data.materials.append(bmat)
    sun = bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')); sun.data.energy = 4; sun.rotation_euler = (0.6, 0.2, 0.5); s.collection.objects.link(sun)
    # 24 photo prints on little wooden stakes: one picture of the programme each (the ball a little further in every one)
    white = bpy.data.materials.new('print_back'); white.use_nodes = True; white.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.92, 0.92, 0.9, 1)
    white.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6
    wood = bpy.data.materials.new('stake'); wood.use_nodes = True; wood.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.36, 0.22, 0.11, 1)
    cards = []
    CW, CH = 0.50, 0.375
    for k in range(TV_N):
        x = -2.0 + 0.55 * k; y = 2.5; zc = 0.58
        root = bpy.data.objects.new(f'CARD_{k + 1:02d}', None); s.collection.objects.link(root); root.location = (x, y, 0)
        cb = bmesh.new(); bmesh.ops.create_cube(cb, size=1.0); cbm = bpy.data.meshes.new(f'cb{k}'); cb.to_mesh(cbm); cb.free()
        back = bpy.data.objects.new(f'CARDB_{k + 1:02d}', cbm); s.collection.objects.link(back); back.parent = root
        back.scale = (CW + 0.03, 0.006, CH + 0.03); back.location = (0, 0, zc); back.data.materials.append(white)
        bv = back.modifiers.new('bv', 'BEVEL'); bv.width = 0.002; bv.segments = 2
        pm = bpy.data.meshes.new(f'pic{k}'); pm.from_pydata([(-CW / 2, 0, -CH / 2), (CW / 2, 0, -CH / 2), (CW / 2, 0, CH / 2), (-CW / 2, 0, CH / 2)], [], [(0, 1, 2, 3)])
        uv = pm.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]
        pic = bpy.data.objects.new(f'CARDP_{k + 1:02d}', pm); s.collection.objects.link(pic); pic.parent = root; pic.location = (0, -0.0035, zc)
        mm = bpy.data.materials.new(f'picm{k}'); mm.use_nodes = True; t = mm.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(f'{VID}/textures/tv/tv_{k + 1:04d}.png'); t.extension = 'EXTEND'
        mm.node_tree.links.new(t.outputs[0], mm.node_tree.nodes['Principled BSDF'].inputs['Base Color']); mm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.35
        pic.data.materials.append(mm)
        sb = bmesh.new(); bmesh.ops.create_cone(sb, cap_ends=True, segments=8, radius1=0.012, radius2=0.010, depth=zc - CH / 2 + 0.06)
        sm = bpy.data.meshes.new(f'st{k}'); sb.to_mesh(sm); sb.free()
        st = bpy.data.objects.new(f'STAKE_{k + 1:02d}', sm); s.collection.objects.link(st); st.parent = root
        st.location = (0, 0.008, (zc - CH / 2 + 0.06) / 2 - 0.02); st.data.materials.append(wood)     # 2 cm into the ground, holds the print from behind
        cards.append(root)
    cam = bpy.data.objects.new('BCAM', bpy.data.cameras.new('BCAM')); s.collection.objects.link(cam); s.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.clip_start = 0.05; cam.data.dof.aperture_fstop = 4.0
    if look == 'ps1':
        objs = [o for o in s.objects if o.type == 'MESH']; ps1.textures(objs, 128); ps1.wobble(objs, 0.004)
    return dict(sc=s, cam=cam, ball=ball, cards=cards)

def card_scale(k, f):
    """card k (0..23) pops in at F_24 + k (24 cards in 24 frames = one second), pops out from OUT0-12, right to left"""
    a = F_24 + k; u = f - a
    s = 0.0 if u < 0 else (0.4, 1.15, 1.0)[u] if u < 3 else 1.0
    b = OUT0 - 12 + (TV_N - 1 - k) * 0.3; v = (f - b) / 4.0
    if v > 0: s *= max(0.0, 1 - ss(v))
    return s

# ---------------------------------------------------------------- cameras
def look_rot(loc, at, roll=0.0):
    q = (at - loc).to_track_quat('-Z', 'Y')
    if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll))
    return q
def path(keys, f):
    """keys: [(frame, loc, at, lens, focus, easing)] -> (loc, at, lens, focus) at frame f (each move eased on its own)"""
    if f <= keys[0][0]: k = keys[0]; return k[1], k[2], k[3], k[4]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= f <= b[0]:
            u = b[5]((f - a[0]) / (b[0] - a[0]))
            return a[1].lerp(b[1], u), a[2].lerp(b[2], u), a[3] + (b[3] - a[3]) * u, a[4].lerp(b[4], u)
    k = keys[-1]; return k[1], k[2], k[3], k[4]

def room_keys(R):
    rig = R['rig']; sc_ = R['scr_c']; bpy.context.scene.frame_set(1); pose_pigeon(R, 1); bpy.context.view_layer.update()
    head = rig.matrix_world @ rig.pose.bones['Chicken_Neck_01_03SHJnt'].head
    eye = head + Vector((0.014, -0.012, -0.012))
    fill_lens = 40.0; d_fill = R['scr_h'] * fill_lens / 36.0 * 0.95
    fill = Vector((sc_.x, R['scr_front'] + d_fill, sc_.z))
    sofa = Vector((1.95, -0.75, 1.10)); P = set_p.PIG_POS
    K = [  # frame, camera, look-at, lens, focus, easing of the move INTO this key
        (1, eye + Vector((0.11, 0.035, 0.015)), eye, 46, eye, eo),                                          # 1: tight on its eye
        (28, head + Vector((0.10, 0.22, 0.03)), sc_ + Vector((0.06, 0, -0.42)), 32, sc_, lambda u: 1 - (1 - max(0, min(1, u))) ** 2),   # 1: pull back over its shoulder -> the glowing TV
        (40, head + Vector((0.09, 0.25, 0.04)), sc_ + Vector((0.05, 0, -0.40)), 32, sc_, ss),                # creep
        (78, head + Vector((-0.10, 0.22, 0.10)), sc_ + Vector((0.00, 0, -0.28)), 34, sc_, eio),               # 2: slow arc up over its head: the frozen picture
        (IN0, fill, sc_, fill_lens, sc_, eo),                                                                  # 3: push through the glass
        (IN1, fill + Vector((0, -0.04, 0)), sc_, fill_lens, sc_, lambda u: u),
    ]
    K2 = [
        (OUT0, fill + Vector((0, -0.03, 0)), sc_, fill_lens, sc_, lambda u: u),
        (OUT1, fill, sc_, fill_lens, sc_, lambda u: u),
        (fr(tw('movement')) + 4, sofa, sc_ + Vector((0, 0, -0.10)), 30, sc_, eo),                            # 5: pull back to OUR view from the sofa
        (fr(tw('movement')) + 20, sofa + Vector((0.04, 0.10, 0.0)), sc_ + Vector((0.02, 0, -0.11)), 30, sc_, ss),
        (250, eye + Vector((0.13, 0.04, 0.02)), eye, 46, eye, eo),                                           # 6: glide down + dive in on its eye
        (268, eye + Vector((0.11, 0.034, 0.017)), eye, 46, eye, ss),                                         #    slow push, it blinks
        (292, P + Vector((0.55, 0.55, 0.10)), P + Vector((-0.05, -0.55, 0.30)), 26, head, eo),                # 7: pull back to a low side view, two quick bobs
        (314, P + Vector((0.60, 0.44, 0.10)), P + Vector((-0.05, -0.62, 0.30)), 26, head, ss),
        (340, head + Vector((0.045, 0.05, 0.03)), sc_, 38, sc_, eio),                                         # 8: POV beside its eye: the TV as a slideshow
        (362, head + Vector((0.045, -0.08, 0.03)), sc_, 40, sc_, ss),
        (378, head + Vector((0.30, -0.06, 0.05)), head, 40, head, eio),                                       #    wrap round to its face
        (392, head + Vector((0.22, -0.26, 0.0)), head, 40, head, ss),
        (F_END, head + Vector((0.16, -0.19, 0.0)), head, 46, head, lambda u: u),                             #    ending: slow push on the puzzled tilt
    ]
    R['eye0'] = eye
    return K, K2

def ball_keys():
    tv0, pitch = TVCAM; at0 = tv0 + Vector((0, math.sin(pitch), -math.cos(pitch))) * 6
    S0 = 25.65                                  # matches the room camera's 95% screen fill of the TV picture (TV cam: 28 mm, 27 mm tall sensor)
    return [  # frame, camera, look-at, lens, focus, easing, sensor
        (IN0, tv0, at0, 28.0, Vector((0, 4, 0.8)), eo),
        (F_24 - 2, Vector((-0.4, -0.2, 1.05)), Vector((-1.1, 4, 0.75)), 22.0, Vector((0, 4, 0.8)), eo),          # keeps flying in: the programme plays
        (F_24 + 14, Vector((0.0, 1.1, 0.85)), Vector((3.4, 2.5, 0.55)), 22.0, Vector((1.0, 2.5, 0.58)), eo),   # 4: back + left: 24 prints pop up in one second
        (OUT0 - 12, Vector((3.8, 1.3, 0.85)), Vector((7.4, 2.5, 0.55)), 22.0, Vector((5.2, 2.5, 0.58)), eio),    # 4: slides along all 24
        (OUT0, tv0, at0, 28.0, Vector((0, 4, 0.8)), eio),                                                    # back to the TV view; prints pop away
        (OUT1, tv0 + Vector((0, -0.05, 0)), at0, 28.0, Vector((0, 4, 0.8)), lambda u: u),
    ]

def set_cam(cam, loc, at, lens, focus, sensor=None):
    cam.location = loc; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = look_rot(loc, at); cam.data.lens = lens
    cam.data.dof.focus_distance = max(0.02, (focus - loc).length)
    if sensor: cam.data.sensor_height = sensor

# ---------------------------------------------------------------- glow outline on the TV (key object, first 2-3 s) - post, from the projected silhouette
def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
def proj_hull(sc, cam, objs, W, H, step=7, zmax=99.0):
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        vs = me.vertices
        for i in range(0, len(vs), step):
            p_ = mw @ vs[i].co
            if p_.z > zmax: continue
            c = world_to_camera_view(sc, cam, p_)
            if c.z > 0: pts.append((round(c.x * W, 1), round((1 - c.y) * H, 1)))
        oe.to_mesh_clear()
    return hull(pts)
GLOW = (30, 80)
def glow_amt(f):
    a, b = GLOW; return ss((f - a) / 6.0) * (1 - ss((f - (b - 8)) / 8.0))
def add_glow(img, tvh, pgh, amt, scale):
    if amt <= 0 or len(tvh) < 3: return img
    W, H = img.size; m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    d.line(tvh + [tvh[0]], fill=255, width=max(2, int(3 * scale)), joint='curve')
    g = m.filter(ImageFilter.GaussianBlur(4 * scale)); g = Image.eval(g, lambda v: min(255, int(v * 2.2)))
    g = Image.composite(g, Image.new('L', (W, H), 0), Image.eval(m, lambda v: 255))
    if len(pgh) >= 3:          # the pigeon is in front of the TV: no glow over it
        pm = Image.new('L', (W, H), 255); ImageDraw.Draw(pm).polygon(pgh, fill=0); g = Image.composite(g, Image.new('L', (W, H), 0), pm)
    a = np.array(img).astype(np.float32); ga = np.array(g).astype(np.float32)[..., None] / 255 * amt
    col = np.array([255, 236, 170], np.float32)
    return Image.fromarray(np.clip(a * (1 - ga * 0.55) + col * ga * 0.9, 0, 255).astype(np.uint8))

# ---------------------------------------------------------------- main
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; LOOK, OUT, F0, F1 = a[0], a[1], int(a[2]), int(a[3]); STEP = int(a[4]) if len(a) > 4 else 1
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    R = build_room(LOOK); B = build_ball(LOOK)
    KR1, KR2 = room_keys(R); KB = ball_keys()
    W, H = (270, 480) if LOOK == 'ps1' else (540, 960)
    if os.environ.get('RES'): W, H = map(int, os.environ['RES'].split('x'))      # e.g. 360x640 for the frame check, 720x1280 for the final
    for s in (R['sc'], B['sc']):
        s.render.resolution_x, s.render.resolution_y = W, H; s.render.image_settings.file_format = 'PNG'
        s.render.use_motion_blur = False
        if os.environ.get('TAA'): s.eevee.taa_render_samples = int(os.environ['TAA'])     # deadline renders: fewer samples
    R['cam'].data.dof.use_dof = B['cam'].data.dof.use_dof = (LOOK == 'clean')
    tmp = os.path.join(OUT, '_tmp'); os.makedirs(tmp, exist_ok=True)
    def render(scene, path):
        scene.render.filepath = path; bpy.ops.render.render(write_still=True, scene=scene.name); return Image.open(path).convert('RGB')
    log = {}
    FR_LIST = [int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(F0, F1 + 1, STEP)
    for f in FR_LIST:
        out = f'{OUT}/f_{f:04d}.png'
        if os.path.exists(out): continue
        w = world(f); imgs = {}
        if w[0] in ('room', 'mix'):
            sc = R['sc']; sc.frame_set(f); pose_pigeon(R, f)
            R['tvnode'].image = R['tvimgs'][tv_index(f) - 1]
            dk = tv_dark(f); R['emit'].default_value = 0.3 if dk else 1.0; R['lights']['tv'].data.energy = 25 if dk else 60
            K = KR1 if f <= IN1 else KR2
            loc, at, lens, foc = path(K, f)
            if f <= 88:      # shots 1-2: aim between the pigeon's head and the screen so BOTH stay in frame (head in the lower foreground)
                hd = R['rig'].matrix_world @ R['rig'].pose.bones['Chicken_Neck_01_03SHJnt'].head
                wh = (1.0 - 0.58 * eio((f - 1) / 27.0) - 0.07 * ss((f - 28) / 50.0)) * (1 - ss((f - 66) / 22.0))     # hands over to the screen for the push
                d = (hd - loc).normalized() * wh + (R['scr_c'] - loc).normalized() * (1 - wh)
                at = loc + d.normalized().lerp((at - loc).normalized(), ss((f - 66) / 22.0))
                if f <= 20: foc = hd.lerp(R['scr_c'], ss((f - 8) / 12.0))
            if 226 <= f <= 276:   # the eye dive follows the live eye (the head turns a little)
                pb = R['rig'].pose.bones['Chicken_Neck_01_03SHJnt']
                if 'eye_local' not in R:
                    sc.frame_set(1); pose_pigeon(R, 1); bpy.context.view_layer.update()
                    R['eye_local'] = (R['rig'].matrix_world @ pb.matrix).inverted() @ R['eye0']
                    sc.frame_set(f); pose_pigeon(R, f); bpy.context.view_layer.update()
                dv = (R['rig'].matrix_world @ pb.matrix @ R['eye_local'] - R['eye0']) * ss((f - 226) / 14.0) * (1 - ss((f - 268) / 8.0))
                loc = loc + dv; at = at + dv; foc = foc + dv
            set_cam(R['cam'], loc, at, lens, foc)
            bpy.context.view_layer.update()
            im = render(sc, f'{tmp}/r.png')
            amt = glow_amt(f)
            if amt > 0:
                tvh = proj_hull(sc, R['cam'], R['tv_meshes'], W, H, zmax=1.185); pgh = proj_hull(sc, R['cam'], [R['body']], W, H, 3)
                im = add_glow(im, tvh, pgh, amt, W / 540)
            imgs['room'] = im
        if w[0] in ('ball', 'mix'):
            s = B['sc']; s.frame_set(f)
            B['ball'].location = ball_xyz(tv_param(f)); B['ball'].rotation_euler.y = 6 * tv_param(f)
            for k, c in enumerate(B['cards']):
                v = card_scale(k, f); c.scale = (max(v, 1e-4),) * 3
            loc, at, lens, foc = path(KB, f)
            if f < F_24 + 6:     # inside the programme: the camera softly follows the bouncing ball (smoothed, so turnarounds stay gentle)
                bx = sum(ball_xyz(tv_param(g_)).x for g_ in range(f - 6, f + 7)) / 13
                k_ = 0.55 * ss((f - IN0) / 8.0) * (1 - ss((f - (F_24 - 14)) / 10.0)); at = at + Vector((bx * k_, 0, 0)); foc = ball_xyz(tv_param(f))
            set_cam(B['cam'], loc, at, lens, foc, 25.65)
            imgs['ball'] = render(s, f'{tmp}/b.png')
        if w[0] == 'mix': im = Image.blend(imgs['room'], imgs['ball'], w[1])
        else: im = imgs[w[0]]
        if LOOK == 'ps1': im = Image.fromarray(ps1.post_array(np.array(im), (540, 960)))
        im.save(out); print('frame', f, w, flush=True)
    os._exit(0)
