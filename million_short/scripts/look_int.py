import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
reset()
bpy.ops.wm.usd_import(filepath=A("assets/interior/store_interior.usdz"))
objs=[o for o in bpy.data.objects if o.type=='MESH']
mn,mx=world_bbox(objs); print("N",len(objs),"BBOX",mn,mx)
for o in objs:
    a,b=world_bbox([o]); print(o.name,[s.material.name for s in o.material_slots][:2],tuple(round(v,2) for v in a),tuple(round(v,2) for v in b),len(o.data.polygons))
for l in bpy.data.objects:
    if l.type=='LIGHT': print("LIGHT",l.name,l.data.type,l.data.energy)
w = bpy.data.worlds.new("w"); bpy.context.scene.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.8,0.85,0.9,1)
setup_render(1000, 700, 16)
c=(mn+mx)/2; ext=(mx-mn)
cam=add_camera((c.x, c.y-ext.y*1.2, mx.z+ext.length*0.6),(c.x,c.y,mn.z),30)
out=sys.argv[-1]; render(out+"_a.png")
# interior views from inside (remove ceiling via camera inside)
cam.location=(mn.x+ext.x*0.1, mn.y+ext.y*0.1, mn.z+ext.z*0.45); look_at(cam,(mx.x,mx.y,mn.z+ext.z*0.3)); cam.data.lens=16
L=bpy.data.objects.new("pl",bpy.data.lights.new("pl",'POINT')); bpy.context.scene.collection.objects.link(L); L.location=c; L.data.energy=ext.length**2*20
render(out+"_b.png")
cam.location=(mx.x-ext.x*0.1, mx.y-ext.y*0.1, mn.z+ext.z*0.45); look_at(cam,(mn.x,mn.y,mn.z+ext.z*0.3)); render(out+"_c.png")
cam.location=(c.x,c.y,mx.z*3+10); look_at(cam,(c.x,c.y+0.01,mn.z)); cam.data.type='ORTHO'; cam.data.ortho_scale=max(ext.x,ext.y)*1.1; render(out+"_top.png")
