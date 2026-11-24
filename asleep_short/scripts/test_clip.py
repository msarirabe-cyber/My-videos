import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import chars, mocap
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
clip, times, out = sys.argv[-3], [float(t) for t in sys.argv[-2].split(',')], sys.argv[-1]
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.samples = 6; scn.cycles.use_denoising = True
bpy.ops.object.light_add(type='SUN', rotation=(0.6,0.3,0.8))
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.5,0.5,0.5,1)
scn.render.resolution_x, scn.render.resolution_y = 300, 300
c = chars.make_burglar()
seq = mocap.Sequence(); seq.add(clip)
res = mocap.apply(c.arm, seq, at=(0, 0), heading=0)
bpy.ops.mesh.primitive_plane_add(size=10)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 3.2
for t in times:
    f = int(t * 30) + 1; scn.frame_set(f)
    h = res.hips[min(f - 1, len(res.hips) - 1)]
    cam.location = (h[0] + 4, h[1] - 4, 1.4); cam.rotation_euler = (math.radians(80), 0, math.radians(45))
    scn.render.filepath = f'{out}/clip_{t:05.1f}.png'; bpy.ops.render.render(write_still=True)
