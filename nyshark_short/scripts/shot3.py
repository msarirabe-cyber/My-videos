"""SHOT 3 (f102-159, 4.20-6.64 s) FOCUS: the snail. Riverbank macro: the tiny freshwater snail on a wet rock slowly turns
its head and eye-stalks toward the camera. Slow push-in. (creepy sting in the sound)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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
# macro camera: low, slow push-in on the head/eye-stalks
EYE = SPOT + SN * 0.018
def cam(f):
    u = ease((f - F0) / (F1 - F0)); v = (f - F0) / (F1 - F0)
    d = 0.16 - 0.07 * (0.6 * u + 0.4 * v)
    dirv = Vector((-0.45, -1.0, 0.18)).normalized()
    return EYE + dirv * d + Vector((0.004 * v, 0, 0)), EYE + Vector((0, -0.004, -0.002)), 45.0
make_cam(cam, F0, F1)
if MODE == 'blend':
    sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=OUT + '.blend')
else:
    ps1.textures([rock, bank], 128); ps1.wobble([rock], 0.0015); ps1.textures(reeds, 32)
    fl = None if MODE == 'final' else [int(x) for x in MODE.split(',')]
    render_frames(OUT, F0, F1, samples=16, frames=fl)
os._exit(0)
