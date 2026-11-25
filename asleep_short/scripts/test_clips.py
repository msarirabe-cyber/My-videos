import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import chars, mocap, shotlib as L
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
clips, out = sys.argv[-2].split(','), sys.argv[-1]
scn, cam = L.scene(res=(240, 300), samples=6)
bpy.ops.object.light_add(type='SUN', rotation=(0.6, 0.3, 0.8))
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
bpy.ops.mesh.primitive_plane_add(size=30)
c = chars.make_burglar()
for clip in clips:
    b = mocap.load_clip(clip); dur = (len(b.local) - 1) * b.frame_time
    seq = mocap.Sequence(); seq.add(clip)
    res = L.apply(c, seq)
    n = 10
    for k in range(n):
        t = dur * k / (n - 1) * 0.98
        f = int(t * 30) + 1; scn.frame_set(f)
        h = L.joint(res, 'Hips', f - 1)
        L.aim(cam, (h[0] + 3.2, h[1] - 3.2, 1.3), (h[0], h[1], 0.85), 32)
        scn.render.filepath = f'{out}/c_{clip}_{k:02d}_{t:04.1f}.png'; bpy.ops.render.render(write_still=True)
