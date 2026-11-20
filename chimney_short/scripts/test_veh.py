import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from vehicles import *
reset(); setup_render(960, 540, 16)
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.38, 0.42, 1)
bpy.ops.object.light_add(type='SUN', rotation=(0.9, 0.1, 0.5)); bpy.context.object.data.energy = 3.0
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat("Fl", (0.35, 0.35, 0.35), 0.8))
fire_truck((-3, 4, 0), 0); police_car((4, -2, 0), 0)
cam = camera(lens=30); aim(cam, (10, -14, 5), (0, 1, 1.2)); render(os.path.join(ROOT, "build/look/veh.png"))
aim(cam, (-12, 12, 4), (0, 1, 1.2)); render(os.path.join(ROOT, "build/look/veh2.png"))
