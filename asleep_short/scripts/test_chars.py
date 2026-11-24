import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import chars, mocap
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
which = sys.argv[-1].split(',')
out = sys.argv[-2]
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.samples = 24; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 540, 960
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.055, 0.065, 1)
bpy.ops.object.light_add(type='AREA', location=(1.5, -3, 3)); L = bpy.context.object; L.data.energy = 600; L.data.size = 3
L.rotation_euler = (Vector((0, 0, 1)) - L.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.light_add(type='AREA', location=(-1.5, 2.5, 2.5)); R = bpy.context.object; R.data.energy = 300; R.data.size = 2
R.rotation_euler = (Vector((0, 0, 1.3)) - R.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=20)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera = cam
for name in which:
    for o in list(bpy.data.objects):
        if o.get('who'): bpy.data.objects.remove(o, do_unlink=True)
    before = set(bpy.data.objects)
    c = getattr(chars, 'make_' + name)()
    for o in bpy.data.objects:
        if o not in before: o['who'] = 1
    seq = mocap.Sequence(); seq.add('idle_still', start=0.5, end=2.5)
    res = mocap.apply(c.arm, seq, at=(0, 0), heading=0)
    scn.frame_set(30)
    if name == 'burglar':
        chars.set_face(c, smile=0.0)
    H = {'kid': 1.56, 'mom': 1.66}.get(name, 1.81)
    for i, (tz, d, lens, yaw) in enumerate([(H * 0.52, 4.6, 40, 15), (H - 0.1, 0.9, 60, 10)]):
        cam.data.lens = lens
        y = math.radians(yaw)
        cam.location = Vector((math.sin(y) * d, -math.cos(y) * d, tz + 0.05))
        cam.rotation_euler = (Vector((0, 0, tz)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scn.render.filepath = f'{out}/{name}_{i}.png'
        bpy.ops.render.render(write_still=True)
