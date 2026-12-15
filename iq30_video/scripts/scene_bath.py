"""iq30 scene 2, shots 5-7 (10.60-20.50): sink search, toilet POV dip, happy brushing.  usage: ... -- OUT MODE F0 F1 [--check]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json
from build import *
import mocap
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE, F0, F1 = args[0], args[1], int(args[2]), int(args[3])
FPS = 24
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def fr(t): return int(round(t * FPS)) + 1
S, C6A, C6B, C7, E = fr(10.60), fr(13.70), fr(15.10), fr(17.90), fr(20.50)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = S; sc.frame_end = E
root, setm = load_set('bath')
def down(x, y, z=1.5): return sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, z)), Vector((0, 0, -1)))[1].z
lid = bpy.data.objects['Material2.572']; piv = Vector((2.722, 3.53, 0.579))
lid.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-100), 4, 'Y') @ Matrix.Translation(-piv) @ lid.matrix_world
bpy.context.view_layer.update()
WZ = 0.40
wm = mat('toilet_water', (0.42, 0.58, 0.66), rough=0.05, spec=0.8)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.1)
water = obj_from_bm(bm, 'WATER', wm); water.location = (2.95, 3.53, WZ); water.scale = (1.2, 0.95, 1)
blob = make_blob((2.95, 3.53, WZ - 0.025), 1.5)
cz = down(3.08, 2.42)
cup = make_cup('CUP', (3.0, 2.42, cz))
tm = mat('tray', (0.8, 0.82, 0.85), rough=0.3, spec=0.5)
bm = bmesh.new(); prof = [(0, 0), (0.07, 0), (0.075, 0.012), (0.07, 0.012), (0.066, 0.004), (0, 0.004)]
vs = [bm.verts.new((r, 0, z)) for r, z in prof]
for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=20, axis=(0, 0, 1), cent=(0, 0, 0))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
tray = obj_from_bm(bm, 'EMPTY_TRAY', tm); tray.location = (3.14, 2.42, cz); tray.scale = (1, 0.45, 1)
floor_z = down(3.7, 3.1); print('FLOOR', floor_z, 'COUNTER', cz)
# ---- "You": shots 5/6a at the sink (calm idle + eyes-led head turns), shot 7 a cut-in turned to the room ----
you, ym, yobj = load_char('you')
def _s5():     # owner 2026-12-02: he bends over the sink looking for the toothpaste
    q = mocap.Sequence(fps=FPS); q.add('look_around', start=0.75, end=3.9); return q
res = apply_facing(you, _s5, S, (3.75, 3.3), (0, -1, 0), floor_z)
upright(you, range(S, C6A + 1))
# shot 6a: turns to the toilet and bends over it (owner 2026-12-02)
you6, ym6, yobj6 = load_char('you')
def _s6():
    q = mocap.Sequence(fps=FPS); q.add('place_object', start=2.2, end=3.55, hold=3.0); return q
res6 = apply_facing(you6, _s6, C6A, (3.78, 3.53), (-1, 0, 0), floor_z)
upright(you6, range(C6A, C6B + 1))
for f in (S + 30, C6A + 20):
    arm_ = you if f < C6A else you6; m_ = ym if f < C6A else ym6
    sc.frame_set(f); lo_, hi_ = bbox(m_); print('BEND', f, 'head', arm_.matrix_world @ arm_.pose.bones[[b.name for b in arm_.pose.bones if mocap.canonical(b.name) == 'Head'][0]].head, 'lowest', round(lo_.z, 3))
you7, ym7, yobj7 = load_char('you')
def _s7():
    q = mocap.Sequence(fps=FPS); q.add('drink_coffee', start=1.25, end=4.4); return q
res7 = apply_facing(you7, _s7, C7, (3.6, 3.35), (0, 1, 0), floor_z)
upright(you7, range(C7, E + 1)); chin_down(you7, range(C7, E + 1), 8)
# brush to the mouth: hand-on-prop IK on the right forearm (the sipping clip stops at the chin)
side7, fwd7, _ = body_axes(you7, C7 + 12)
H7b = [b.name for b in you7.pose.bones if mocap.canonical(b.name) == 'Head'][0]
F7 = [b.name for b in you7.pose.bones if mocap.canonical(b.name) == 'RightForeArm'][0]
t7 = bpy.data.objects.new('MOUTH_T', None); sc.collection.objects.link(t7)
p7 = bpy.data.objects.new('MOUTH_P', None); sc.collection.objects.link(p7)
c7 = you7.pose.bones[F7].constraints.new('IK'); c7.target = t7; c7.pole_target = p7; c7.chain_count = 2; c7.pole_angle = math.radians(-90)
for f in range(C7, E + 1):
    sc.frame_set(f); hb_ = you7.pose.bones[H7b]; mouth = you7.matrix_world @ (hb_.head + (hb_.tail - hb_.head) * 0.25) + fwd7 * 0.1 + Vector((0, 0, -0.035))
    t7.location = mouth + side7 * 0.16 + Vector((0, 0, -0.02)); t7.keyframe_insert('location', frame=f)
    p7.location = mouth + side7 * 0.7 + Vector((0, 0, -0.15)) - fwd7 * 0.1; p7.keyframe_insert('location', frame=f)
    c7.influence = ss((f - (C7 + 4)) / 10); c7.keyframe_insert('influence', frame=f)
HAND = [b.name for b in you.pose.bones if mocap.canonical(b.name) == 'RightHand'][0]
HEAD = [b.name for b in you7.pose.bones if mocap.canonical(b.name) == 'Head'][0]
fingers = [b.name for b in you.pose.bones if 'Fingers_R' in b.name and not b.name.endswith('_end')]
for arm_ in (you, you6, you7):
    for f in range(S, E + 1):
        for n in fingers:
            b_ = arm_.pose.bones[n]; b_.rotation_mode = 'XYZ'; b_.rotation_euler = (math.radians(70 if 'Lower' in n else 60), 0, 0); b_.keyframe_insert('rotation_euler', frame=f)
faces.key(ym6, S, 'sad'); faces.key(ym6, fr(14.3), 'shocked'); faces.key(ym6, fr(14.7), 'neutral')
faces.key(ym, S, 'neutral'); faces.key(ym, fr(12.06), 'shocked'); faces.key(ym, fr(12.9), 'sad'); faces.key(ym, fr(13.4), 'blink'); faces.key(ym, fr(13.4) + 4, 'sad')
faces.key(ym7, S, 'smile'); faces.key(ym7, fr(18.55), 'big grin'); faces.key(ym7, fr(19.7), 'blink'); faces.key(ym7, fr(19.7) + 4, 'big grin')
# ---- toothbrush: in his fist (shots 5, 6a, 7); free-moving in the POV (6b) ----
tb = make_toothbrush('TB'); tb.rotation_mode = 'QUATERNION'
smear = make_blob((0, 0, 0), 0.18); smear.parent = tb; smear.location = (0.178, 0, 0.012); smear.scale = (1.6, 0.9, 0.5)
def fist_matrix(arm_):
    W = arm_.matrix_world; pb = arm_.pose.bones[HAND]; w = W @ pb.head; t = W @ pb.tail
    along = (t - w).normalized(); side_ax = (W @ pb.matrix).col[0].xyz.normalized(); nrm = along.cross(side_ax).normalized()
    x = -side_ax; z = nrm; y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4()
    c = w + along * 0.05 - nrm * 0.015
    return Matrix.Translation(c - x * 0.07) @ R
pov_cam = (Vector((3.12, 3.53, 1.08)), Vector((2.92, 3.53, 0.38)))
DIP0, DIP1, DIP2 = fr(16.0), fr(16.6), fr(17.3)
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
for f in range(S, E + 1):
    if C6B <= f < C7:
        a = Vector((3.06, 3.56, 0.80)); b = Vector((2.93, 3.54, 0.53)); c2 = Vector((3.02, 3.55, 0.74))
        p = a.lerp(b, ss((f - DIP0) / (DIP1 - DIP0))) if f < DIP1 else b.lerp(c2, ss((f - DIP1) / (DIP2 - DIP1)))
        R = Matrix.Rotation(math.radians(-72), 4, 'Y') @ Matrix.Rotation(math.radians(180), 4, 'Z') @ Matrix.Rotation(math.radians(180), 4, 'X')   # head down in the bowl, handle up to his hand, bristles down
        tb.matrix_world = Matrix.Translation(p) @ R.to_3x3().to_4x4() @ Matrix.Translation((-0.18, 0, 0))
    else:
        sc.frame_set(f)
        if f >= C7:
            hp = you7.matrix_world @ you7.pose.bones[HAND].head; ht = you7.matrix_world @ you7.pose.bones[HAND].tail
            grip = hp + (ht - hp) * 0.5
            x = -side7; z = -fwd7; y = z.cross(x)
            Mm = Matrix.Translation(grip + side7 * 0.04) @ Matrix((x, y, z)).transposed().to_4x4()
            w = ss((f - (C7 + 6)) / 8); M0 = fist_matrix(you7)
            tb.matrix_world = M0.lerp(Mm, w) if w < 1 else Mm
        else: tb.matrix_world = fist_matrix(you6 if f >= C6A else you)
    tb.keyframe_insert('location', frame=f); tb.keyframe_insert('rotation_quaternion', frame=f)
# owner 2026-12-02: his hand holds the brush when he dips it (6b): right-arm IK to the handle grip
F6 = [b.name for b in you6.pose.bones if mocap.canonical(b.name) == 'RightForeArm'][0]
t6 = bpy.data.objects.new('DIP_T', None); sc.collection.objects.link(t6)
p6 = bpy.data.objects.new('DIP_P', None); sc.collection.objects.link(p6)
c6 = you6.pose.bones[F6].constraints.new('IK'); c6.target = t6; c6.pole_target = p6; c6.chain_count = 2; c6.pole_angle = math.radians(-90)
side6, fwd6, hip6 = body_axes(you6, C6B)
for f in range(S, E + 1):
    sc.frame_set(f)
    t6.location = tb.matrix_world @ Vector((0.045, 0, 0)); t6.keyframe_insert('location', frame=f)
    p6.location = hip6 + side6 * 0.7 + Vector((0, 0, 0.9)); p6.keyframe_insert('location', frame=f)
    c6.influence = 1.0 if C6B <= f < C7 else 0.0; c6.keyframe_insert('influence', frame=f)
for fc in you6.animation_data.action.fcurves:
    if 'constraints' in fc.data_path:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
for o, v in ((smear, True),):
    for f_, hid in ((S, True), (DIP1, False)):
        o.hide_render = hid; o.keyframe_insert('hide_render', frame=f_)
for o in yobj6:
    for f_, hid in ((S, True), (C6A, False), (C7, True)):
        o.hide_render = hid; o.keyframe_insert('hide_render', frame=f_)
for o in yobj:
    for f_, hid in ((S, False), (C6A, True)):
        o.hide_render = hid; o.keyframe_insert('hide_render', frame=f_)
for o in yobj7:
    for f_, hid in ((S, True), (C7, False)):
        o.hide_render = hid; o.keyframe_insert('hide_render', frame=f_)
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == 'hide_render':
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
# ---- light ----
world((0.8, 0.8, 0.8), 0.12)
area((3.7, 3.7, 2.6), (0, 0, 0), 1.6, 90, (1.0, 0.93, 0.85))
area((3.6, 2.9, 1.9), (-40, 0, 0), 0.8, 20, (1.0, 0.96, 0.9))
area((3.7, 4.2, 1.8), (-110, 0, 0), 0.8, 35, (0.9, 0.95, 1.0))    # rim from behind
# ---- cameras (hard cuts; a different gentle move per shot) ----
cam = camera((0, 0, 0), (0, 1, 0), 30)
def ease(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def put(f, loc, look, lens):
    cam.location = loc; cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
sc.frame_set(C7 + 20); H7 = (you7.matrix_world @ you7.pose.bones[HEAD].head).copy()
for f in range(S, E + 1):
    sc.frame_set(f); hd = you7.matrix_world @ you7.pose.bones[HEAD].head
    if f < C6A:      # 5: slow lateral slide along the counter: him -> the empty spot
        u = ease((f - S) / (C6A - S))
        put(f, Vector((2.7, 3.55, 1.75)).lerp(Vector((2.8, 3.3, 1.6)), u), Vector((3.7, 2.95, 1.2)).lerp(Vector((3.35, 2.6, 1.0)), ss((f - fr(11.9)) / 26)), 22)
    elif f < C6B:    # 6a: over-the-shoulder push toward the toilet
        u = ease((f - C6A) / (C6B - C6A))
        put(f, Vector((3.75, 2.62, 1.8)).lerp(Vector((3.6, 2.72, 1.7)), u), Vector((3.3, 3.53, 0.95)).lerp(Vector((3.1, 3.53, 0.75)), u), 18)
    elif f < C7:     # 6b: POV into the bowl, slow push down
        u = ease((f - C6B) / (C7 - C6B))
        put(f, Vector((3.4, 4.0, 1.5)).lerp(Vector((3.3, 3.92, 1.4)), u), Vector((2.97, 3.53, 0.45)), 30)   # over his right shoulder into the bowl
    else:            # 7: slow push-in on his face, still moving on the last frame
        u = (f - C7) / (E - C7)
        put(f, (H7 + Vector((-0.22, 0.85, -0.02))).lerp(H7 + Vector((-0.14, 0.6, -0.02)), u), H7 + Vector((0, 0, -0.08)), 30)
for f in (C7, C7 + 20, E):
    sc.frame_set(f); print('P7', f, you7.matrix_world @ you7.pose.bones[HEAD].head, 'hand', you7.matrix_world @ you7.pose.bones[HAND].head, 'tb', tb.matrix_world.translation)
json.dump({'dip': [DIP0, DIP1, DIP2], 'cuts': [C6A, C6B, C7]}, open(OUT + '/bath_info.json', 'w'))
if '--top' in sys.argv:
    sc.frame_set(S + 30); print('TOP cam', cam.matrix_world.translation, 'head', you.matrix_world @ you.pose.bones[HEAD if HEAD in you.pose.bones else 0].head)
    mk = bpy.data.objects.new('MK', None); sc.collection.objects.link(mk)
    bpy.ops.mesh.primitive_cone_add(radius1=0.12, depth=0.3, location=cam.matrix_world.translation); cone = bpy.context.object
    cone.rotation_euler = cam.rotation_euler; cone.data.materials.append(mat('red', (1, 0, 0)))
    top = bpy.data.objects.new('TOPC', bpy.data.cameras.new('TOPC')); sc.collection.objects.link(top)
    top.location = (3.7, 3.6, 2.6); top.data.type = 'ORTHO'; top.data.ortho_scale = 3.9; top.data.clip_start = 0.05; sc.camera = top
    for o in setm:
        lo_, hi_ = bbox([o])
        if lo_.z > 2.2: o.hide_render = True
    render(f'{OUT}/top.png', 480, 480, 4); os._exit(0)
if '--check' in sys.argv:
    for f in ((C6B + 3, DIP0 + 6, DIP1, DIP2) if '--six' in sys.argv else (S, fr(11.5), fr(12.5), fr(13.4), C6A + 5, C6B + 3, DIP0 + 6, DIP1, DIP2, C7 + 3, fr(18.8), E - 1)):
        sc.frame_set(f); render(f'{OUT}/bchk_{f:03d}.png', 480, 270, 8)
    os._exit(0)
if MODE == 'ps1':
    ps1_apply(setm, 128, 0.5); ps1.textures([blob, water, cup, tray, tb, smear], 32); ps1.wobble([o for o in setm])
STEP = int(os.environ.get('STEP', 1))
IW = int(os.environ.get('IW', 480)); OW = int(os.environ.get('OW', 960))
for f in ([int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(F0, F1 + 1, STEP)):
    if os.path.exists(f'{OUT}/ps1_{f:04d}.png'): continue
    sc.frame_set(f)
    if MODE == 'raw': render(f'{OUT}/raw_{f:04d}.png', 960, 540, 16)
    else:
        render(f'{OUT}/lo_{f:04d}.png', IW, IW * 9 // 16, 8); ps1.post(f'{OUT}/lo_{f:04d}.png', f'{OUT}/ps1_{f:04d}.png', (OW, OW * 9 // 16))
os._exit(0)
