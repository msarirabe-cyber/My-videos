import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/home/user/franz_work/set_test.blend")
for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.startswith("Eiffel"): continue
    mw=o.matrix_world; rem=[]
    for p in o.data.polygons:
        c=mw@p.center
        if abs(c.x)<4.6 and c.y<-38.8 and c.z>56.5 and c.z<63: rem.append((round(c.x,2),round(c.y,2),round(c.z,2)))
    if rem:
        ys=[r[1] for r in rem]; zs=[r[2] for r in rem]
        print(o.name,len(rem),"y",min(ys),max(ys),"z",min(zs),max(zs))
        import collections; print(collections.Counter((r[1],r[2]) for r in rem).most_common(8))
