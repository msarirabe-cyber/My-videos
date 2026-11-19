import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
reset()
bpy.ops.wm.usd_import(filepath=A("assets/walmart/Gm_Walmart.usdz"))
objs=[o for o in bpy.data.objects if o.type=='MESH']
mn,mx=world_bbox(objs)
print("N",len(objs),"bbox",mn,mx, "mats",len(bpy.data.materials))
import collections
for o in sorted(objs,key=lambda o:-o.dimensions.length)[:25]:
    print(o.name, tuple(round(v,2) for v in o.dimensions), len(o.data.polygons), [s.material.name for s in o.material_slots][:3])
