"""Animate the rigged marine: walk -> sprint -> stop and salute (3 s @ 30 fps) and render.
usage: python marine_anim.py RIGGED.blend OUTDIR [frames e.g. 1-90 or 15,45,80] [samples] [W H]
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

BLEND, OUT = sys.argv[1], sys.argv[2]
FR = sys.argv[3] if len(sys.argv) > 3 else '1-90'
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 16
RES = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (540, 960)
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
arm = bpy.data.objects['MarineRig']
FPS, NF = 30, 90


def ss(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def nz(v):
    v = Vector(v); return v.normalized()


def Rx(a): return Matrix.Rotation(a, 3, 'X')
def Rz(a): return Matrix.Rotation(a, 3, 'Z')


bones = arm.data.bones
REST = {b.name: dict(B=b.matrix_local.to_3x3(), d0=(b.tail_local - b.head_local).normalized(),
                     head=b.head_local.copy(), length=b.length) for b in bones}
ORDER = [b.name for b in bones]                      # parents were created before children
L = {k: REST[k]['length'] for k in REST}


def two_bone(S, W, l1, l2, pole):
    """Return (upper dir, lower dir) so a chain from S reaches W, bending toward pole."""
    d = W - S; dist = min(d.length, l1 + l2 - 1e-4); dn = d.normalized()
    a = math.acos(max(-1, min(1, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist))))
    pn = (pole - dn * pole.dot(dn)).normalized()
    elbow = S + (dn * math.cos(a) + pn * math.sin(a)) * l1
    return (elbow - S).normalized(), (S + dn * dist - elbow).normalized()


# ---------------- motion ----------------
state = dict(phi=0.0, y=0.0)
poses = []
for f in range(NF):
    t = f / FPS
    w_sp = ss(0.85, 1.15, t) * (1 - ss(1.85, 2.2, t))
    w_st = ss(1.9, 2.3, t)
    w_wk = max(0.0, 1 - w_sp - w_st)
    freq = 0.95 * w_wk + 1.55 * w_sp
    speed = 1.45 * w_wk + 5.6 * w_sp
    if f: state['phi'] += 2 * math.pi * freq / FPS; state['y'] -= speed / FPS
    phi = state['phi']
    amp = math.radians(24) * w_wk + math.radians(40) * w_sp
    lean = math.radians(4) * w_wk + math.radians(17) * w_sp
    dirs, rots = {}, {}
    leg_h = []
    for sd, sx, ph in (('L', 1, phi), ('R', -1, phi + math.pi)):
        th = amp * math.sin(ph)
        if th < 0: th *= 0.6 if w_sp > 0.5 else 0.85
        swing = max(0.0, math.cos(ph - 0.35))
        knee = (math.radians(6) + math.radians(52) * swing ** 1.6) * w_wk + (math.radians(10) + math.radians(110) * swing ** 1.5) * w_sp
        knee += math.radians(2) * w_st
        dirs[f'thigh.{sd}'] = nz((sx * 0.06, -math.sin(th), -math.cos(th)))
        dirs[f'shin.{sd}'] = nz((sx * 0.03, -math.sin(th - knee), -math.cos(th - knee)))
        fa = 0.08 + 0.25 * swing * (w_wk + w_sp) - 0.25 * max(0, -math.sin(ph)) * w_sp
        dirs[f'foot.{sd}'] = nz((sx * 0.05, -math.cos(fa), -math.sin(fa)))
        leg_h.append(L[f'thigh.{sd}'] * math.cos(th) + L[f'shin.{sd}'] * math.cos(th - knee))
        # arms swing opposite to the same-side leg
        ka = 0.75 * w_wk + 1.15 * w_sp
        a = -ka * th
        el = math.radians(14) * w_wk + math.radians(88) * w_sp + math.radians(6) * w_st
        dirs[f'upper_arm.{sd}'] = nz((sx * (0.12 + 0.1 * w_sp), -math.sin(a), -math.cos(a)))
        dirs[f'forearm.{sd}'] = nz((sx * 0.03 - sx * 0.25 * w_sp, -math.sin(a + el), -math.cos(a + el)))
        dirs[f'hand.{sd}'] = dirs[f'forearm.{sd}']
    full = L['thigh.L'] + L['shin.L']
    drop = max(leg_h) - full
    twist = math.radians(5) * math.sin(phi) * (w_wk + 0.6 * w_sp)
    rots['hips'] = Rz(-twist * 0.6)
    rots['spine'] = Rx(lean * 0.5)
    rots['chest'] = Rx(lean * 0.5) @ Rz(twist)
    rots['neck'] = Rx(-lean * 0.45); rots['head'] = Rx(-lean * 0.35)
    # salute (right hand to the brow)
    s = ss(2.2, 2.6, t)
    if s > 0:
        S = REST['upper_arm.R']['head'] + Vector((0, 0, drop))
        brow = REST['head']['head'] + Vector((-0.055, -0.115, 0.10 + drop))
        hd = nz((0.8, -0.15, 0.55))
        W = brow - hd * L['hand.R']
        ua, fa_ = two_bone(S, W, L['upper_arm.R'], L['forearm.R'], Vector((-1, -0.35, -0.6)))
        for k, v in (('upper_arm.R', ua), ('forearm.R', fa_), ('hand.R', hd)):
            dirs[k] = (dirs[k] * (1 - s) + v * s).normalized()
    poses.append(dict(dirs=dirs, rots=rots, loc=Vector((0, state['y'], drop - 0.015 * w_sp * abs(math.sin(2 * phi))))))

# ---------------- apply as keyframes ----------------
arm.animation_data_clear()
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
for f, P in enumerate(poses):
    Rw = {}
    for name in ORDER:
        b = bones[name]; R = REST[name]
        Rp = Rw[b.parent.name] if b.parent else Matrix.Identity(3)
        if name in P['dirs']:
            cur = Rp @ R['d0']
            W = cur.rotation_difference(P['dirs'][name]).to_matrix() @ Rp
        else:
            W = Rp @ P['rots'].get(name, Matrix.Identity(3))
        Rw[name] = W
        local = Rp.inverted() @ W
        pb = arm.pose.bones[name]
        pb.rotation_quaternion = (R['B'].inverted() @ local @ R['B']).to_quaternion()
        pb.keyframe_insert('rotation_quaternion', frame=f + 1)
    hp = arm.pose.bones['hips']
    hp.location = REST['hips']['B'].inverted() @ P['loc']
    hp.keyframe_insert('location', frame=f + 1)

# ---------------- scene ----------------
sc.frame_start, sc.frame_end = 1, NF; sc.render.fps = FPS
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, -6, 0))
gnd = bpy.context.object; gm = bpy.data.materials.new('Ground'); gm.use_nodes = True; nt = gm.node_tree
gb = nt.nodes['Principled BSDF']; gb.inputs['Roughness'].default_value = 0.95
nz_ = nt.nodes.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 6; nz_.inputs['Detail'].default_value = 8
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.06, 0.05, 0.03, 1); cr.color_ramp.elements[1].color = (0.13, 0.12, 0.07, 1)
nt.links.new(nz_.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], gb.inputs['Base Color'])
gnd.data.materials.append(gm)
wd = bpy.data.worlds.new('Sky'); sc.world = wd; wd.use_nodes = True
bg = wd.node_tree.nodes['Background']
sky = wd.node_tree.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
try: sky.sun_elevation = math.radians(35); sky.sun_rotation = math.radians(120)
except Exception: pass
wd.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
sd_ = bpy.data.lights.new('Sun', 'SUN'); sd_.energy = 3.5; sd_.angle = math.radians(2)
sun = bpy.data.objects.new('Sun', sd_); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(35))
cd = bpy.data.cameras.new('Cam'); cd.lens = 40; cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
for f, P in enumerate(poses):
    y = P['loc'].y
    cam.location = (3.4, y - 2.2, 1.25)
    tgt = Vector((0, y - 0.35, 0.92))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=f + 1); cam.keyframe_insert('rotation_euler', frame=f + 1)

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = RES
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -1.0
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'marine_anim_test.blend'), compress=True)
if '-' in FR:
    a, b = map(int, FR.split('-')); frames = range(a, b + 1)
else:
    frames = [int(x) for x in FR.split(',')]
for fr in frames:
    fn = os.path.join(OUT, f'f{fr:04d}.jpg')
    if os.path.exists(fn): continue
    sc.frame_set(fr); sc.render.filepath = fn
    bpy.ops.render.render(write_still=True)
    print('FRAME', fr, flush=True)
print('DONE')
