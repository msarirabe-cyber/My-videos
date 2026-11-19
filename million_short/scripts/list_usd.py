import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
reset()
bpy.ops.wm.usd_import(filepath=A("assets/walmart/Gm_Walmart.usdz"))
for o in bpy.data.objects:
    if o.type!='MESH': continue
    mn,mx=world_bbox([o])
    tex=None
    for n in o.material_slots[0].material.node_tree.nodes:
        if n.type=='TEX_IMAGE': tex=n.image.name
    print(o.name, "min",tuple(round(v,2) for v in mn),"max",tuple(round(v,2) for v in mx), len(o.data.polygons), tex)
