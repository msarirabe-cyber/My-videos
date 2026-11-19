import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
reset()
bpy.ops.wm.usd_import(filepath=A("assets/interior/store_interior.usdz"))
for n in ("Object_0","Object_2"): bpy.data.objects[n].hide_render=True
w = bpy.data.worlds.new("w"); bpy.context.scene.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1)
setup_render(1100, 760, 12)
cam=add_camera((0,0,30),(0,0.01,0),30); cam.data.type='ORTHO'; cam.data.ortho_scale=15.5
out=sys.argv[-1]; render(out+"_top2.png")
cam.data.type='PERSP'; cam.data.lens=18
for i,(l,t) in enumerate([((6.5,3.8,1.7),(-6,-3,0.8)),((-6.3,-3.2,1.7),(5,3,0.8)),((6.5,-3.8,1.7),(-5,3,0.8))]):
    cam.location=l; look_at(cam,t); render(out+"_v%d.png"%i)
