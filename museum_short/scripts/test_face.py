import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fool_face
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=fool_face.OUT)
arm = bpy.data.objects['Fool']
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 2.0
L = bpy.data.lights.new('k', 'AREA'); L.energy = 60; L.size = 1; lo = bpy.data.objects.new('k', L); sc.collection.objects.link(lo); lo.location = (-0.6, -1.0, 2.0)
lo.rotation_euler = (Vector((0, 0, 1.62)) - lo.location).to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.view_transform = 'AgX'
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
sc.render.resolution_x = 360; sc.render.resolution_y = 420
hc = Vector((0, -0.03, 1.62))
names = sys.argv[-1].split(',')
for e in names:
    fool_face.set_expr(arm, e)
    for k, p in (('f', (0.12, -0.95, 1.66)),):
        cam.location = p; cam.rotation_euler = (hc - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(HERE, '..', 'build', f'fx_{e}.png'); bpy.ops.render.render(write_still=True)
