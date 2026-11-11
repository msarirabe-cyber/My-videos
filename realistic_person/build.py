"""Build a realistic human in Blender from the CC0 MakeHuman base mesh.
usage: python build.py DATA_DIR OUT_DIR [clay|final] [samples] [shot]
"""
import sys, os, math
import numpy as np
import bpy, bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mhload import load_obj, apply_target, fit_mhclo, pose, rotmat

DATA, OUT = sys.argv[1], sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else 'clay'
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 64
SHOT = sys.argv[5] if len(sys.argv) > 5 else 'portrait'
RES = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (540, 960)
os.makedirs(OUT, exist_ok=True)


def mh2b(P):                       # MakeHuman (decimetres, Y-up, face +Z) -> Blender (metres, Z-up, face -Y)
    P = np.asarray(P, float)
    return np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1) * 0.1


# ---------------- geometry ----------------
V, VT, F = load_obj(f'{DATA}/base.obj')
apply_target(V, f'{DATA}/caucasian-male-young.target', 1.0)
apply_target(V, f'{DATA}/male-young-averagemuscle-averageweight-maxheight.target', 0.0)


def arm_down(b, out_tilt, fwd):
    def f(H, T):
        d = T[b] - H[b]; d /= np.linalg.norm(d)
        sx = 1 if H[b][0] > 0 else -1
        t = np.array([sx * out_tilt, -1, fwd]); t /= np.linalg.norm(t)
        ax = np.cross(d, t); ang = math.asin(min(1, np.linalg.norm(ax)))
        if np.dot(d, t) < 0: ang = math.pi - ang
        return rotmat(ax, ang)
    return f


def bend(b, axis, ang):
    return lambda H, T: rotmat(axis, ang)


V = pose(V, f'{DATA}/default.mhskel', f'{DATA}/default_weights.mhw', {
    'upperarm01.L': arm_down('upperarm01.L', 0.22, 0.04), 'upperarm01.R': arm_down('upperarm01.R', 0.22, 0.04),
    'lowerarm01.L': bend('lowerarm01.L', (1, 0, 0), -0.18), 'lowerarm01.R': bend('lowerarm01.R', (1, 0, 0), -0.18),
})


def make_mesh(name, groups, smooth=True):
    sel = [f for f in F if f[0] in groups]
    used = sorted({i for f in sel for i in f[1]})
    remap = {o: n for n, o in enumerate(used)}
    me = bpy.data.meshes.new(name)
    me.from_pydata(mh2b(V[used]).tolist(), [], [[remap[i] for i in f[1]] for f in sel])
    uv = me.uv_layers.new(name='UVMap')
    k = 0
    for f in sel:
        for t in f[2]:
            uv.data[k].uv = VT[t] if t >= 0 else (0, 0); k += 1
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob, np.array(used)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

body, body_idx = make_mesh('Body', {'body'})
scalp, _ = make_mesh('ScalpHelper', {'helper-hair'})
lash, _ = make_mesh('LashHelper', {g for g in {f[0] for f in F} if 'eyelashes' in g})

# eyes
EP, eobj = fit_mhclo(f'{DATA}/high-poly.mhclo', V)
EV, EVT, EF = load_obj(eobj)
me = bpy.data.meshes.new('Eyes')
me.from_pydata(mh2b(EP).tolist(), [], [f[1] for f in EF])
uv = me.uv_layers.new(name='UVMap'); k = 0
for f in EF:
    for t in f[2]:
        uv.data[k].uv = EVT[t]; k += 1
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
eyes = bpy.data.objects.new('Eyes', me); bpy.context.collection.objects.link(eyes)

import json as _json
_sk = _json.load(open(f'{DATA}/default.mhskel'))
JNT = {k: mh2b(V[v].mean(0)[None])[0] for k, v in _sk['joints'].items()}
def grp_center(g):
    idx = sorted({i for f in F if f[0] == g for i in f[1]}); return mh2b(V[idx]).mean(0)
TEETH = (grp_center('helper-upper-teeth') + grp_center('helper-lower-teeth')) / 2
BV = np.array([v.co[:] for v in body.data.vertices])
print('height m', BV[:, 2].max() - BV[:, 2].min(), 'verts', len(BV))
np.save(f'{OUT}/bodyverts.npy', BV)

# ---------------- render setup ----------------
zmin = BV[:, 2].min()
for ob in (body, scalp, lash, eyes):
    ob.location.z -= zmin
BV[:, 2] -= zmin
for k in JNT: JNT[k] = JNT[k] - np.array([0, 0, zmin])
TEETH = TEETH - np.array([0, 0, zmin])
EYEV = np.array([v.co[:] for v in eyes.data.vertices]); EYEV[:, 2] -= zmin
EYE_L = EYEV[EYEV[:, 0] > 0].mean(0); EYE_R = EYEV[EYEV[:, 0] < 0].mean(0)
scalp.hide_render = True; lash.hide_render = True
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = RES
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.45
for _lk in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: sc.view_settings.look = _lk; break
    except TypeError: pass


def add_light(name, typ, loc, rot, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if typ == 'AREA': ld.shape = 'RECTANGLE'; ld.size = size[0]; ld.size_y = size[1]
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc; lo.rotation_euler = [math.radians(a) for a in rot]
    return lo


def aim(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


head_top = BV[:, 2].max()
HEAD = Vector((0, BV[BV[:, 2] > head_top - 0.25][:, 1].mean(), head_top - 0.12))
key = add_light('Key', 'AREA', (-1.25, -0.75, head_top + 0.3), (0, 0, 0), 110, (1.0, 1.0), (1.0, 0.95, 0.9)); aim(key, HEAD)
fill = add_light('Fill', 'AREA', (1.2, -1.0, head_top - 0.1), (0, 0, 0), 9, (1.2, 1.2), (0.9, 0.95, 1.0)); aim(fill, HEAD)
rim = add_light('Rim', 'AREA', (0.6, 0.9, head_top + 0.3), (0, 0, 0), 90, (0.5, 1.2), (1.0, 0.97, 0.95)); aim(rim, HEAD)
rim2 = add_light('Rim2', 'AREA', (-0.7, 0.8, head_top + 0.1), (0, 0, 0), 50, (0.5, 1.2)); aim(rim2, HEAD)

world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.055, 0.06, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.25

# backdrop
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 2.0, 0), rotation=(math.radians(90), 0, 0))
bd = bpy.context.object; bd.name = 'Backdrop'
bm = bpy.data.materials.new('Backdrop'); bm.use_nodes = True
bm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.11, 0.12, 0.13, 1)
bm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
bd.data.materials.append(bm)

cam_d = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.sensor_width = 36
if SHOT == 'full':
    cam_d.lens = 50; cam.location = (0.0, -5.6, 1.0); aim(cam, (0, 0, 0.92))
elif SHOT == 'threequarter':
    cam_d.lens = 85; cam.location = (-1.12, -1.0, head_top - 0.08); aim(cam, (0, HEAD.y + 0.01, head_top - 0.18))
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 5.6
    cam_d.dof.focus_distance = (Vector(EYE_R) - cam.location).length
elif SHOT == 'bust':
    cam_d.lens = 85; cam.location = (-0.35, -2.6, head_top - 0.2); aim(cam, (0, HEAD.y, head_top - 0.32))
else:
    cam_d.lens = 85; cam.location = (-0.38, -1.45, head_top - 0.1); aim(cam, (0, HEAD.y, head_top - 0.17))
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 5.6
    cam_d.dof.focus_distance = (Vector(EYE_R) - cam.location).length

sub = body.modifiers.new('Subd', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2

if MODE == 'clay':
    cm = bpy.data.materials.new('Clay'); cm.use_nodes = True
    cm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.6, 0.55, 0.5, 1)
    body.data.materials.append(cm); eyes.data.materials.append(cm)
else:
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'look.py')).read())

sc.render.filepath = f'{OUT}/{MODE}_{SHOT}.png'
bpy.ops.render.render(write_still=True)
if MODE == 'final':
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/realistic_person.blend', compress=True)
print('DONE', sc.render.filepath)
