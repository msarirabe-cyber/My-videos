import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from chars import *
reset(); setup_render(1600, 960, 24)
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.3, 0.33, 0.38, 1)
bpy.ops.object.light_add(type='SUN', rotation=(0.9, 0.1, 0.5)); bpy.context.object.data.energy = 3.0
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(mat("Fl", (0.4, 0.4, 0.4), 0.8))
cs = [make_jesse(), make_mr("ff1", "FF1"), make_mr("ff2", "FF2"), make_mr("cop1", "Cop1"), make_mr("cop2", "Cop2")]
for i, c in enumerate(cs):
    seq = mocap.Sequence(30); seq.add("idle", 0.5, 2.0)
    mocap.apply(c.arm, seq, start_frame=1, at=(-3.2 + 1.6 * i, 0), heading=0)
bpy.context.scene.frame_set(20)
cam = camera(lens=50); aim(cam, (0, -9.5, 1.3), (0, 0, 0.95)); render(os.path.join(ROOT, "build/look/chars_front.png"))
aim(cam, (-3.2 + 6, -5.5, 1.3), (-3.2, 0, 0.95)); cam.data.lens = 80; render(os.path.join(ROOT, "build/look/chars_jside.png"))
