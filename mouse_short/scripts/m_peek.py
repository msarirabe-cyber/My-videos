"""Quick look at one asset: python m_peek.py -- WHICH OUT.png [view: front|side|top]"""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
a = sys.argv[sys.argv.index('--') + 1:]
which, out = a[0], a[1]; view = a[2] if len(a) > 2 else 'front'
R = '/home/user/My-videos/assets'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
P = {'mouse': f'{R}/animals/mouse/source/mouse.glb', 'anat1': f'{R}/props/human_anatomy/anatomy_stylize.glb',
     'anat2': f'{R}/props/human_anatomy/anatomy_texture.glb', 'apt': f'{R}/buildings/modern_apartment_interior/Modern_apartment_interior.usdz',
     'kid': f'{R}/buildings/kidman_room/Kidman_Room.usdz', 'bed': f'{R}/props/hospital_bed/source/BED ASSEST_2.fbx'}[which]
if P.endswith('.glb'): bpy.ops.import_scene.gltf(filepath=P)
elif P.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=P)
else: bpy.ops.import_scene.fbx(filepath=P)
bpy.context.view_layer.update()
for o in sc.objects:
    if o.type == 'ARMATURE' and o.animation_data and os.environ.get('ACT'):
        o.animation_data.action = next(x for x in bpy.data.actions if os.environ['ACT'] in x.name)
sc.frame_set(int(os.environ.get('FR', '1')))
ms = [o for o in sc.objects if o.type == 'MESH' and len(o.data.vertices) > 100 and not o.hide_render]
for o in sc.objects:
    if o.type == 'MESH' and o.name == 'Icosphere': o.hide_render = True
if os.environ.get('HIDE'):
    for o in sc.objects:
        if o.type == 'MESH' and any(k == o.name for k in os.environ['HIDE'].split(',')): o.hide_render = True
if os.environ.get('HIDEZ'):
    for o in sc.objects:
        if o.type == 'MESH' and min((o.matrix_world @ Vector(c)).z for c in o.bound_box) > float(os.environ['HIDEZ']): o.hide_render = True
dg = bpy.context.evaluated_depsgraph_get()
lo = Vector((1e9,) * 3); hi = -lo
for o in ms:
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    for vv in me.vertices:
        w = oe.matrix_world @ vv.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    oe.to_mesh_clear()
c = (lo + hi) / 2; d = (hi - lo).length
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.eevee.taa_render_samples = 16; sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.25, 0.27, 0.3, 1)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (0.8, 0.2, 0.6)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
dirs = {'front': Vector((0, -1, 0.25)), 'side': Vector((1, 0, 0.2)), 'top': Vector((0.01, -0.3, 1)), 'back': Vector((0, 1, 0.25)), 'iso': Vector((0.8, -1, 0.7))}
v = dirs[view].normalized()
if os.environ.get('CAM'):
    x = [float(t) for t in os.environ['CAM'].split(',')]; cam.location = x[:3]; tgt = Vector(x[3:6]); cam.data.lens = x[6]
else:
    cam.location = c + v * d * 1.1; tgt = c; cam.data.lens = 35
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.clip_start = 0.01; cam.data.clip_end = 1e5
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
print('BOUNDS', lo, hi)
os._exit(0)
