"""Keith Short checkpoint 1 stills. usage: python keith_stills.py OUTDIR CHAR [samples]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
from keith_chars import *

OUT, CH = sys.argv[1], sys.argv[2]; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 24
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
cam_h = 1.0; dist = 4.4
if CH == 'keith':
    arm, objs = load_keith(); P = Poser(arm, BABY_MAP['hips'])
    P.apply(remap(stand_pose(), BABY_MAP)); cam_h = 0.48; dist = 2.2
elif CH in ('allen', 'searcher_g'):
    arm, objs, P = load_allen(CH); P.apply(stand_pose())
    put_hat(arm, P, 'head', 'rancher' if CH == 'allen' else 'knit', (0.2, 0.13, 0.07) if CH == 'allen' else (0.35, 0.05, 0.04),
            lift=0.17 if CH == 'allen' else 0.13, scale=1.0)
elif CH in ('grandma', 'grandpa', 'searcher_d'):
    arm, objs, P = load_rpm(CH); P.apply(remap(stand_pose(), DAVE_MAP))
    if CH != 'grandma': put_hat(arm, P, 'Head', 'fedora' if CH == 'grandpa' else 'knit', (0.15, 0.12, 0.09) if CH == 'grandpa' else (0.1, 0.12, 0.2), lift=0.16, scale=0.95)
elif CH == 'searcher_i':
    arm, objs, P = load_iwi(); P.apply(stand_pose())
    put_hat(arm, P, 'head', 'knit', (0.45, 0.4, 0.3), lift=0.13, fwd=-0.03)
_ms = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm]
_dz = -lowest_z(leg_meshes(_ms) if CH != 'keith' else _ms)
arm.location.z += _dz; bpy.context.view_layer.update()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.65, 0.72, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.5
bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(mat('Snow', (0.8, 0.82, 0.86), 0.7))
for n, loc, e in (('Key', (-2.2, -2.6, 3.0), 900), ('Fill', (2.6, -2.0, 1.6), 250), ('Rim', (1.5, 2.5, 2.8), 500)):
    ld = bpy.data.lights.new(n, 'AREA'); ld.energy = e * (0.35 if CH == 'keith' else 1); ld.size = 2
    o = bpy.data.objects.new(n, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, cam_h)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cd = bpy.data.cameras.new('c'); cd.lens = 45; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
for view, loc in (('front', (0, -dist, cam_h + 0.05)), ('side', (dist, 0, cam_h + 0.05))):
    cam.location = loc; cam.rotation_euler = (Vector((0, 0, cam_h)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'{CH}_{view}.png'); bpy.ops.render.render(write_still=True)
print('DONE', CH)
