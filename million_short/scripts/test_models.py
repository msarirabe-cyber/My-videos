import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import models as MD
reset()
W = MD.import_walmart(); I = MD.import_interior()
print("WM bbox", W["bbox"])
w = bpy.data.worlds.new("w"); bpy.context.scene.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.8,0.85,0.95,1)
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); bpy.context.scene.collection.objects.link(sun); sun.rotation_euler=(0.6,0.2,0.4); sun.data.energy=3
L=bpy.data.objects.new("pl",bpy.data.lights.new("pl",'AREA')); bpy.context.scene.collection.objects.link(L); L.location=(3,5,3.8); L.data.size=8; L.data.energy=2000
setup_render(900, 900, 12)
cam=add_camera((0,-30,8),(0,0,6),24)
out=sys.argv[-1]; render(out+"_front.png")
cam.location=(0,-8,1.7); look_at(cam,(0,3,1.5)); cam.data.lens=24; render(out+"_door.png")
cam.location=(0,6,1.7); look_at(cam,(0,-3,1.4)); render(out+"_inside.png")
