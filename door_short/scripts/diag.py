import bpy,os
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/door_short/door.blend')
sc=bpy.context.scene; sc.frame_set(50); dg=bpy.context.evaluated_depsgraph_get()
bar=bpy.data.objects['push_bar']; trb=BVHTree.FromObject(bar.evaluated_get(dg),dg); inv=bar.matrix_world.inverted()
for o in [o for o in bpy.data.objects if o.type=='MESH' and o.find_armature()]:
    oe=o.evaluated_get(dg); me=oe.to_mesh(); res={}
    for v in me.vertices:
        p=o.matrix_world@v.co; lp=inv@p; loc,nr,_,d=trb.find_nearest(lp)
        if loc is not None and (lp-loc).dot(nr)<0 and d>0.003:
            ov=o.data.vertices[v.index]; g=max(ov.groups,key=lambda g:g.weight) if ov.groups else None
            nm=o.vertex_groups[g.group].name if g else '?'; res[nm]=max(res.get(nm,0),round(d*1000,1))
    if res: print(o.name,res)
os._exit(0)
