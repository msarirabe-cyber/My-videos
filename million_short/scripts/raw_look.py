import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
reset()
out = sys.argv[-1]
cs = [load_char("alice","alice"), load_char("mr","mr"), load_char("manager","man")]
for i,c in enumerate(cs):
    c.root.location.x += (i-1)*1.0
    print(c.name, [m.name for m in c.meshes], [s.material.name if s.material else None for m in c.meshes for s in m.material_slots])
w = bpy.data.worlds.new("w"); w.color=(0.8,0.8,0.8); bpy.context.scene.world=w
w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.8,0.8,0.8,1)
setup_render(900, 800, 24)
add_camera((0,-4.5,1.0),(0,0,0.9),40)
render(out+"_front.png")
cam=bpy.context.scene.camera; cam.location=(0,4.5,1.0); look_at(cam,(0,0,0.9)); render(out+"_back.png")
