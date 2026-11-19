import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
reset()
bpy.ops.wm.usd_import(filepath=A("assets/walmart/Gm_Walmart.usdz"))
w = bpy.data.worlds.new("w"); bpy.context.scene.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.8,0.85,0.9,1)
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); bpy.context.scene.collection.objects.link(sun); sun.rotation_euler=(0.6,0.2,0.4); sun.data.energy=3
setup_render(1000, 700, 16)
cam=add_camera((-4,-30,14),(-3.5,0,0),35)
out=sys.argv[-1]
render(out+"_a.png")
cam.location=(-3.5,0,40); look_at(cam,(-3.5,0.01,0)); render(out+"_top.png")
cam.location=(-3.5,-14,1.5); look_at(cam,(-3.5,0,1)); render(out+"_front.png")
cam.location=(10,12,6); look_at(cam,(-3.5,0,0)); render(out+"_back.png")
