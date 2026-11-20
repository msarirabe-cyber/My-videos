import bpy, bmesh, numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='/home/user/My-videos/assets/buildings/throne_room/Throne_room.usdz')
for o in bpy.data.objects:
    if o.type!='MESH' or o.name in ['Object_%d'%i for i in range(14)]: continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    M=o.matrix_world; seen=set()
    for v in bm.verts:
        if v.index in seen: continue
        stack=[v]; comp=[]
        seen.add(v.index)
        while stack:
            x=stack.pop(); comp.append(x)
            for e in x.link_edges:
                y=e.other_vert(x)
                if y.index not in seen: seen.add(y.index); stack.append(y)
        P=np.array([list(M@c.co) for c in comp]); lo=P.min(0); hi=P.max(0)
        c=(lo+hi)/2
        if -2<c[0]<2 and 11.5<c[1]<14.5 and hi[2]-lo[2]>0.3:
            print('PART',o.name,len(comp),lo.round(2),hi.round(2))
