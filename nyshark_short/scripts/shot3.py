"""SHOT 3 (f102-159, 4.20-6.64 s) FOCUS: the snail. Riverbank macro: the tiny freshwater snail on a wet rock slowly turns
its head and eye-stalks toward the camera. Slow push-in. (creepy sting in the sound)"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
MODE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'blend'
F0, F1 = SHOTS[3]; OUT = X + '/shot3'
sc = new_scene(F0, F1)
# wet river boulder (built: displaced icosphere, wet dark stone texture)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=0.5)
rng0 = np.random.default_rng(8); ph = rng0.uniform(0, 6, 6)
for v in bm.verts:
    p = v.co.copy(); n = 0.05 * math.sin(p.x * 7 + ph[0]) * math.cos(p.y * 6 + ph[1]) + 0.025 * math.sin(p.x * 17 + p.z * 13 + ph[2]) + 0.012 * math.sin(p.y * 31 + ph[3])
    v.co = p * (1 + n); v.co.z *= 0.5; v.co.x *= 1.25
sm_ = bpy.data.materials.new('wetstone'); sm_.use_nodes = True; nt = sm_.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = 0.8; b.inputs['Specular IOR Level'].default_value = 0.25
tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 70.0; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.65
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.09, 0.08, 0.065, 1); cr.color_ramp.elements[1].color = (0.30, 0.26, 0.20, 1)
nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.002
nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 120.0; nt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
nt.links.new(nz2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[1].position = 0.75
rock = obj_from_bm(bm, 'ROCK', sm_)
for p in rock.data.polygons: p.use_smooth = True
rock.location.z = 0.12; bpy.context.view_layer.update()
# top of the rock near the middle
dg = bpy.context.evaluated_depsgraph_get()
best = None
for dx in np.linspace(-0.3, 0.3, 13):
    for dy in np.linspace(-0.3, 0.3, 13):
        h = sc.ray_cast(dg, Vector((dx, dy, 5)), Vector((0, 0, -1)))
        if h[0] and (best is None or h[1].z > best[0].z): best = (h[1], h[2])
TOP, NRM = best; print('rock top', TOP, NRM)
# flatter spot slightly down from the summit, facing the camera side
spot = None
for r in np.linspace(0.02, 0.25, 24):
    h = sc.ray_cast(dg, Vector((TOP.x - r * 0.3, TOP.y - r, 5)), Vector((0, 0, -1)))
    if h[0] and h[2].z > 0.9 and h[0] and h[4] == rock: spot = (h[1], h[2]); break
SPOT, SN = spot or best; print('snail spot', SPOT, SN)
root, sms = load_snail('SNAIL', 0.035)
root.location = SPOT + SN * 0.0005
q = Vector((0, 0, 1)).rotation_difference(SN)
YAW0, YAW1 = math.radians(-60), math.radians(-28)          # body turns slowly toward the camera
def place(f):
    u = ease((f - F0 - 8) / 34.0)
    root.rotation_mode = 'QUATERNION'; root.rotation_quaternion = q @ Euler((0, 0, YAW0 + (YAW1 - YAW0) * u)).to_quaternion()
    root.keyframe_insert('rotation_quaternion', frame=f)
for f in range(F0, F1 + 1, 2): place(f)
sk = sms[0].data.shape_keys.key_blocks
for f, fm, le, re_ in ((F0, 0.0, 0.0, 0.0), (F0 + 10, 0.0, 0.0, 0.0), (F0 + 36, 0.55, 0.8, 0.0), (F0 + 46, 0.6, 0.9, 0.35), (F1, 0.62, 0.95, 0.4)):
    sk['front move'].value = fm; sk['left eye'].value = le; sk['right eye'].value = re_
    for k in ('front move', 'left eye', 'right eye'): sk[k].keyframe_insert('value', frame=f)
# macro camera: low, slow push-in on the head/eye-stalks
EYE = SPOT + SN * 0.018
sc.frame_set(F0); bpy.context.view_layer.update()
SIDE = (root.matrix_world.to_3x3().normalized() @ Vector((1, 0, 0))).normalized()
FOC = EYE + SIDE * 0.012                        # owner 2026-12-09: snail + the rifle at its right side in frame
def cam(f):
    u = ease((f - F0) / (F1 - F0)); v = (f - F0) / (F1 - F0)
    d = 0.135 - 0.045 * (0.6 * u + 0.4 * v)
    dirv = Vector((-0.45, -1.0, 0.18)).normalized()
    return FOC + dirv * d + Vector((0.004 * v, 0, 0)), FOC + Vector((0, -0.004, -0.004)), 42.0
make_cam(cam, F0, F1)
# --- owner 2026-12-09: the snail holds a rifle by its side and smiles evilly
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
SN_OBJ = sms[0]
sc.frame_set(F0); bpy.context.view_layer.update()
grin = evil_grin_decal(SN_OBJ, (0.075, 0.18), 0.25, (F0, F1)); sc.frame_set(F0)
rifle, rparts, MUZ = load_sg553('SG553', 1.0)                     # owner upload (CC BY): SG553 assault rifle
R0 = rifle.rotation_euler.to_quaternion()                        # the FBX import rotation (Y-up file)
rifle.parent = SN_OBJ; rifle.matrix_parent_inverse.identity(); rifle.rotation_mode = 'QUATERNION'
S_RIF = rifle.scale.copy()
# held at its right side, aimed forward (-Y of the snail) and a little up, resting on the rock and against the body
AIM = Euler((math.radians(8), 0, math.radians(230))).to_quaternion()  # muzzle forward-right (profile to the lens), up 8 deg
def rifle_at(xb, zb=0.0, kick=0.0, climb=0.0):
    q = AIM @ Euler((math.radians(climb), 0, 0)).to_quaternion()
    rifle.rotation_quaternion = q @ R0; rifle.scale = S_RIF
    rifle.location = Vector((xb, -0.05, zb)) + (q @ Vector((0, -kick, 0)))
def rifle_pts():
    sc.frame_set(F0); dg = bpy.context.evaluated_depsgraph_get(); inv = SN_OBJ.matrix_world.inverted(); out = []
    for o in rparts:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = inv @ o.matrix_world
        out += [M @ v.co for v in me.vertices]; e.to_mesh_clear()
    return out
def clearance():
    worst = 9
    for f in range(F0, F1 + 1, 4):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(SN_OBJ, dg)
        inv = SN_OBJ.matrix_world.inverted()
        for o in rparts:
            e = o.evaluated_get(dg); me = e.to_mesh(); M = inv @ o.matrix_world
            for vi in range(0, len(me.vertices), 3):
                d = bvh.find_nearest(M @ me.vertices[vi].co)[3]
                if d is not None: worst = min(worst, d)
            e.to_mesh_clear()
    return worst
# rifle vertices in the armature's own space (rest), to pose candidates fast
sc.frame_set(F0); dg = bpy.context.evaluated_depsgraph_get(); Ainv = rifle.matrix_world.inverted(); VA = []
for o in rparts:
    e = o.evaluated_get(dg); me = e.to_mesh(); M = Ainv @ o.matrix_world
    VA += [tuple(M @ v.co) for v in me.vertices]; e.to_mesh_clear()
VA = np.array(VA)[::2]; R0M = R0.to_matrix(); SR = Matrix.Diagonal(S_RIF)
SHOTS3 = [f for f in range(F0 + 6, F1 - 1, 2) if not (124 <= f < 128 or 142 <= f < 145)]
sc['shots3'] = json.dumps(SHOTS3)
def pose_for(f, camL, bvh, xb0):
    """rifle at the snail's right side, aimed at the camera, lowest point resting on the rock, just touching the body"""
    xb, zb = xb0, 0.2
    for it in range(3):
        d = (camL - Vector((xb, -0.05, zb + 0.1))).normalized(); q = d.to_track_quat('Y', 'Z')
        M3 = np.array(q.to_matrix() @ R0M @ SR); P = VA @ M3.T
        zb = -P[:, 2].min() + 0.004
        def gap(x):
            Q = P + np.array([x, -0.05, zb]); return min(bvh.find_nearest(Vector(v))[3] for v in Q[::2])
        x = 1.3; g = gap(x)
        while g > 0.02: x -= max(0.004, g * 0.5); g = gap(x)
        while g > 0.006: x -= 0.002; g = gap(x)
        def inside(x):                                  # ray parity along +X for posed vertices near the body
            Q = P + np.array([x, -0.05, zb]); n_in = 0
            for v in Q:
                v = Vector(v)
                if bvh.find_nearest(v)[3] > 0.012: continue
                o, k = v.copy(), 0
                for _ in range(20):
                    h = bvh.ray_cast(o, Vector((1, 0, 0)))
                    if h[0] is None: break
                    k += 1; o = h[0] + Vector((1e-5, 0, 0))
                n_in += k % 2
            return n_in
        while inside(x) and x < 1.3: x += 0.001        # back off until nothing pokes into the snail
        xb = x
    return xb, zb, q
xb = 1.3
for f in range(F0, F1 + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(SN_OBJ, dg)
    cw = sc.camera.matrix_world; dcam = (cw.translation - SN_OBJ.matrix_world.translation).length
    tgt = cw.translation + cw.to_3x3() @ Vector((0.18 * dcam, -0.05 * dcam, 0))   # ~10 deg beside the lens: still at the camera, shows its length
    camL = SN_OBJ.matrix_world.inverted() @ tgt
    xb, zb, q = pose_for(f, camL, bvh, xb)
    fire = f in SHOTS3
    qt = q @ Euler((math.radians(2.5 if fire else 0.0), 0, 0)).to_quaternion()
    rifle.rotation_quaternion = qt @ R0; rifle.scale = S_RIF
    rifle.location = Vector((xb, -0.05, zb)) + q @ Vector((0, -0.02 if fire else 0.0, 0))
    rifle.keyframe_insert('location', frame=f); rifle.keyframe_insert('rotation_quaternion', frame=f)
print('rifle aimed at the camera, last x', round(xb, 3))
# bolt cycling (bone local Y = along the gun, back on each shot)
bo = rifle.pose.bones['bolt']
for f in range(F0, F1 + 1):
    bo.location = (0, -0.6 if f in SHOTS3 else 0.0, 0); bo.keyframe_insert('location', frame=f)
for fc in rifle.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
SCLW = SN_OBJ.matrix_world.to_scale().x
def rifle_inside(dg, bvh):
    inv = SN_OBJ.matrix_world.inverted(); n_in = 0
    for o in rparts:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
        for v in me.vertices:
            q = inv @ (M @ v.co)
            if bvh.find_nearest(q)[3] * SCLW >= 0.002: continue
            k, p0 = 0, q.copy()
            for _ in range(20):
                h = bvh.ray_cast(p0, Vector((1, 0, 0)))
                if h[0] is None: break
                k += 1; p0 = h[0] + Vector((1e-5, 0, 0))
            n_in += k % 2
        e.to_mesh_clear()
    return n_in
nfix = 0
WOB = [m for o in list(rparts) + [SN_OBJ] for m in o.modifiers if m.name.startswith('ps1_wobble')]
for f in range(F0, F1 + 1):
    for _ in range(40):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(SN_OBJ, dg)
        n_snap = rifle_inside(dg, bvh)                                   # as rendered (PS1 vertex snap on)
        for m in WOB: m.show_viewport = False
        dg = bpy.context.evaluated_depsgraph_get(); n_raw = rifle_inside(dg, BVHTree.FromObject(SN_OBJ, dg))   # and unsnapped (as the QA scan sees it)
        for m in WOB: m.show_viewport = True
        if not (n_snap or n_raw): break
        rifle.location.x += 0.0015; rifle.keyframe_insert('location', frame=f); nfix += 1
        for fc in rifle.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
print('rifle clearance pushes', nfix)
# --- shooting effects: muzzle flash (1 frame per round), tracer, brass casings that land and stay on the rock
rng3 = np.random.default_rng(11)
BL = Vector(rifle['barrel_local']); UL = Vector(rifle['up_local']); RL = BL.cross(UL).normalized()
fm = bpy.data.materials.new('muzzleflash'); fm.use_nodes = True; nt = fm.node_tree; bsd = nt.nodes['Principled BSDF']
bsd.inputs['Base Color'].default_value = (1.0, 0.6, 0.15, 1); bsd.inputs['Emission Color'].default_value = (1.0, 0.55, 0.12, 1)
bsd.inputs['Emission Strength'].default_value = 9.0
bm = bmesh.new()                                   # 3 crossed star blades + a short cone
for k in range(3):
    a = math.pi * k / 3; c, s_ = math.cos(a), math.sin(a)
    pts = [(0, 0, 0), (c * 0.05, s_ * 0.05, 0.05), (0, 0, 0.16), (-c * 0.05, -s_ * 0.05, 0.05)]
    bm.faces.new([bm.verts.new(p) for p in pts])
bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.02, radius2=0.045, depth=0.06, matrix=Matrix.Translation((0, 0, 0.03)))
flash = obj_from_bm(bm, 'FLASH', fm); flash.visible_shadow = False
flash.parent = rifle; flash.matrix_parent_inverse.identity(); flash.rotation_mode = 'QUATERNION'
qf = Vector((0, 0, 1)).rotation_difference(BL)
SHOT_SET = set(SHOTS3)
for f in range(F0, F1 + 1):
    on = f in SHOT_SET
    flash.hide_render = not on; flash.keyframe_insert('hide_render', frame=f)
    sz = rng3.uniform(1.4, 2.0) / rifle.scale.x          # flash about 0.25-0.3 snail lengths
    flash.location = MUZ; flash.rotation_quaternion = qf @ Euler((0, 0, rng3.uniform(0, 6.28))).to_quaternion()
    flash.scale = (sz, sz, sz * rng3.uniform(0.9, 1.3))
    for k in ('location', 'rotation_quaternion', 'scale'): flash.keyframe_insert(k, frame=f)
for fc in flash.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
tm = mat('tracer', (1.0, 0.85, 0.5), rough=0.5, emit=12.0); brass = mat('brass', (0.75, 0.55, 0.18), rough=0.3, spec=0.8)
brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.9
UW = SN_OBJ.matrix_world.to_scale().x               # metres per snail unit
casings, tracers = [], []
for n_, f in enumerate(SHOTS3):
    sc.frame_set(f); bpy.context.view_layer.update(); A = rifle.matrix_world; R3 = A.to_3x3().normalized()
    mw = A @ MUZ; dw = (R3 @ BL).normalized(); rw = (R3 @ RL).normalized(); uw = (R3 @ UL).normalized()
    away = A.translation - SN_OBJ.matrix_world.translation; away.z = 0
    if rw.dot(away) < 0: rw = -rw                     # eject on the side away from the snail
    # tracer: thin glowing streak flying out along the barrel for 2 frames
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0004, radius2=0.0004, depth=0.03)
    tr = obj_from_bm(bm, 'TRACER%d' % n_, tm); tr.visible_shadow = False; tr.rotation_mode = 'QUATERNION'
    tr.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dw)
    tr.hide_render = True; tr.keyframe_insert('hide_render', frame=F0); tr.hide_render = False; tr.keyframe_insert('hide_render', frame=f)
    for k, dist in ((0, 0.02), (1, 0.09)):
        tr.location = mw + dw * dist; tr.keyframe_insert('location', frame=f + k)
    tr.hide_render = True; tr.keyframe_insert('hide_render', frame=f + 2); tracers.append(tr)
    # casing: ejected to the right of the receiver, tumbles, lands on the rock and stays there
    ep = mw - dw * (0.55 * UW) + uw * (0.04 * UW)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.00028, radius2=0.00024, depth=0.002)
    cs = obj_from_bm(bm, 'CASING%d' % n_, brass); cs.rotation_mode = 'XYZ'
    v0 = rw * rng3.uniform(0.10, 0.14) + uw * rng3.uniform(0.10, 0.16) - dw * rng3.uniform(0.0, 0.03); g = 1.5
    spin = Vector((rng3.uniform(8, 14), rng3.uniform(-4, 4), rng3.uniform(-6, 6)))
    cs.hide_render = True; cs.keyframe_insert('hide_render', frame=F0); cs.hide_render = False; cs.keyframe_insert('hide_render', frame=f)
    landed = None
    for k in range(0, F1 - f + 1):
        t_ = k / FPS; p = ep + v0 * t_ + Vector((0, 0, -0.5 * g * t_ * t_))
        if landed is None:
            dg = bpy.context.evaluated_depsgraph_get(); h = sc.ray_cast(dg, p + Vector((0, 0, 0.01)), Vector((0, 0, -1)))
            if h[0] and h[4] == rock and p.z <= h[1].z + 0.00028 and k > 1:
                landed = (h[1] + h[2] * 0.00028, rng3.uniform(0, 6.28))
        if landed is None:
            cs.location = p; cs.rotation_euler = tuple(spin * t_)
        else:
            nrm = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), landed[0] + Vector((0, 0, 0.01)), Vector((0, 0, -1)))[2]
            q_ = Vector((0, 0, 1)).rotation_difference(nrm) @ Euler((math.radians(90), 0, landed[1])).to_quaternion()
            cs.location = landed[0]; cs.rotation_euler = q_.to_euler()
        cs.keyframe_insert('location', frame=f + k); cs.keyframe_insert('rotation_euler', frame=f + k)
    casings.append(cs)
sc['casings'] = json.dumps([c.name for c in casings])
sc['rifle_parts'] = json.dumps([o.name for o in rparts]); sc['grin'] = json.dumps([o.name for o in grin])
# shallow river water around the rock, bank + reeds behind
wm = mat('river', (0.16, 0.24, 0.22), rough=0.06, spec=0.8)
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=60, y_segments=60, size=30)
for v in bm.verts: v.co.z = 0.004 * math.sin(v.co.x * 9) * math.cos(v.co.y * 7)
water = obj_from_bm(bm, 'RIVER', wm); water.location.z = 0.0
for p in water.data.polygons: p.use_smooth = True
bank = obj_from_bm(bmesh.new(), 'BANK', mat('mud', (0.22, 0.17, 0.1), rough=0.9))
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=30, y_segments=10, size=1)
for v in bm.verts: v.co.x *= 30; v.co.y = 4 + (v.co.y + 0.5) * 8; v.co.z = -0.1 + 0.6 * (v.co.y - 4) / 8 + 0.08 * math.sin(v.co.x)
bank = obj_from_bm(bm, 'BANK', mat('grassbank', (0.2, 0.28, 0.1), rough=0.95, img=noise_image('gb', (0.2, 0.28, 0.1), 0.06, 32, 9)))
rng = np.random.default_rng(4); reeds = []
rmat = mat('reed', (0.32, 0.42, 0.16), rough=0.7)
for i in range(70):
    bm = bmesh.new(); H = rng.uniform(0.9, 1.7); w0 = rng.uniform(0.012, 0.02); bend = rng.uniform(-0.2, 0.25); n = 6
    vs = []
    for k in range(n + 1):
        t = k / n; w = w0 * (1 - t * 0.9); x = bend * t * t
        vs.append((bm.verts.new((x - w, 0, H * t)), bm.verts.new((x + w, 0.003, H * t))))
    for k in range(n): bm.faces.new((vs[k][0], vs[k][1], vs[k + 1][1], vs[k + 1][0]))
    r = obj_from_bm(bm, 'REED%d' % i, rmat)
    r.location = (rng.uniform(-2.5, 2.5), rng.uniform(1.0, 3.2), -0.02); r.rotation_euler.z = rng.uniform(0, 6.28)
    reeds.append(r)
world((0.62, 0.74, 0.92), 1.0); sun((42, 0, 200), 3.2, (1.0, 0.95, 0.85))
rim = bpy.data.objects.new('RIM', bpy.data.lights.new('RIM', 'AREA')); sc.collection.objects.link(rim)
rim.data.energy = 0.25; rim.data.size = 0.1; rim.location = SPOT + Vector((0.1, 0.25, 0.15))
rim.rotation_euler = (SPOT - rim.location).to_track_quat('-Z', 'Y').to_euler()
if MODE == 'blend':
    sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=OUT + '.blend')
else:
    ps1.textures([rock, bank], 128); ps1.wobble([rock], 0.0015); ps1.textures(reeds, 32)
    fl = None if MODE == 'final' else [int(x) for x in MODE.split(',')]
    render_frames(OUT, F0, F1, samples=16, frames=fl)
os._exit(0)
