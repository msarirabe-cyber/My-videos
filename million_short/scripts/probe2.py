import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import models as MD
from mathutils import Vector
reset(); I = MD.import_interior(); import set_build as SB; SB.MAT.clear()
for o in I["objs"]:
    if o.name.split(".")[0] in ("Object_0","Object_2"): o.hide_viewport=True
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
print("height map (world). rows y, cols x")
xs=[x/2 for x in range(-6,24)]
print("      "+" ".join("%5.1f"%x for x in xs))
for yy in range(15,-5,-1):
    y=yy/2; row=[]
    for x in xs:
        h,loc,n,i,ob,m=sc.ray_cast(dg,Vector((x,y,3.85)),Vector((0,0,-1)))
        row.append("%5.2f"%loc.z if h else "  -  ")
    print("%5.1f "%y+" ".join(row))
