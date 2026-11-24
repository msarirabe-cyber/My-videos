import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import chars, mocap
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
out = sys.argv[-1]
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.samples = 24; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 400, 400
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.055, 0.065, 1)
bpy.ops.object.light_add(type='AREA', location=(0.6, -1.5, 2.2)); L = bpy.context.object; L.data.energy = 150; L.data.size = 1
L.rotation_euler = (Vector((0, 0, 1.6)) - L.location).to_track_quat('-Z', 'Y').to_euler()
c = chars.make_burglar()
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.lens = 85; cam.location = (0.15, -0.75, 1.68)
cam.rotation_euler = (Vector((0, 0, 1.64)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
for i, v in enumerate([dict(), dict(eyesClosed=1, mouthOpen=1), dict(eyesHalf=1, smile=1), dict(eyesHalf=0.5, smile=0.6)]):
    chars.set_face(c, eyesClosed=0, eyesHalf=0, mouthOpen=0, smile=0)
    chars.set_face(c, **v)
    scn.render.filepath = f'{out}/face_{i}.png'; bpy.ops.render.render(write_still=True)
