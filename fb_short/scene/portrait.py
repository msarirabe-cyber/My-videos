"""Render Parker's profile photo for the social page (from the cool_man model)."""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chars, poses, world
bpy.ops.wm.read_factory_settings(use_empty=True)
world.render_setup(512, 512, samples=32)
P, pm, pa = chars.load_parker(beanie=False)
p = poses.stand(P.rest_pose())
poses.look(p, yaw=0.25, pitch=-0.05)
P.store(1, p, (0, 0, 0), 0.25)
P.bake()
s = bpy.context.scene
s.frame_set(1)
c = world.cam('pc', 85)
c.location = (0.35, -1.25, 1.66)
world.look_at(c, (0.0, 0, 1.6))
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.3, 0.45, 0.75, 1)
import sets
sets.box('bgwall', -3, 3, 1.5, 1.6, 0, 4, sets.mat('bgm', (0.25, 0.42, 0.75), rough=0.9))
for r, e in [((math.radians(50), 0, math.radians(-40)), 4), ((math.radians(70), 0, math.radians(140)), 2)]:
    l = world.light('k', 'SUN', (0, 0, 5), e, (1, 0.95, 0.9), rot=r)
s.render.filepath = sys.argv[-1]
if len(sys.argv) > 2 and sys.argv[-2] == "beanie": pass
bpy.ops.render.render(write_still=True)
