import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import models as MD
from mathutils import Vector
reset(); W=MD.import_walmart(); I = MD.import_interior()
for o in bpy.data.objects:
    if o.name.startswith("DoorCut") or o.name.startswith("InteriorVolume"): o.hide_viewport=True
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for x in (-3,-1.5,0,1.5,3):
  for z in (1.2,):
    p=Vector((x,-8,z)); hits=[]
    for k in range(8):
        h,loc,n,i,ob,m=sc.ray_cast(dg,p,Vector((0,1,0)))
        if not h or loc.y>9: break
        hits.append((ob.name,round(loc.y,2))); p=loc+Vector((0,0.002,0))
    print(x,z,hits)
for o in I["objs"]:
    if o.type=='MESH':
        a,b=world_bbox([o])
        if a.y<-1: print("INT",o.name,tuple(round(v,2) for v in a),tuple(round(v,2) for v in b))
