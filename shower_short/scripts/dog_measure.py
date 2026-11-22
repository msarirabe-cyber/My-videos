import bpy, sys, numpy as np
from mathutils import Matrix
R="/home/user/My-videos/assets/"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=R+"animals/german_shepherd/German_Shepherd.usdz")
a=bpy.data.objects['skeleton']; print("skeleton bones",len(a.data.bones),[b.name for b in a.data.bones][:60])
for o in bpy.data.objects:
    if o.type=='MESH': print(o.name,[m.type for m in o.modifiers],[g.name for g in o.vertex_groups][:50], len(o.vertex_groups))
sk=bpy.data.objects['skin0'].matrix_world
pts=[]
for o in bpy.data.objects:
    if o.type!='MESH': continue
    if o.name in('Object_5','Object_6','Object_7'): o.matrix_world=sk.copy()
    co=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    mw=np.array(o.matrix_world); P=co@mw[:3,:3].T+mw[:3,3]
    print(o.name,P.min(0).round(1),P.max(0).round(1)); 
    if o.name in('Object_0','Object_1'): pts.append(P)
P=np.concatenate(pts)
# dog faces +Y; slices along y
print("-- y slices: y n  x[min,max] z[min,max]")
for y in np.arange(-100,80,6):
    Q=P[np.abs(P[:,1]-y)<2]
    if len(Q)<3: continue
    L=Q[Q[:,0]>7.5]
    print(f"{y:6.0f} n={len(Q):4d} x[{Q[:,0].min():6.1f},{Q[:,0].max():6.1f}] z[{Q[:,2].min():6.1f},{Q[:,2].max():6.1f}]  zs: "+" ".join(f"{v:.0f}" for v in np.percentile(Q[:,2],[5,25,50,75,95])))
print("-- z slices (legs): z | rear (y<-20): y[min,max] xL | front (y>0)")
for z in np.arange(-8,60,4):
    Q=P[np.abs(P[:,2]-z)<1.5]
    r=Q[(Q[:,1]<-15)&(Q[:,0]>7.5)]; f=Q[(Q[:,1]>-5)&(Q[:,0]>7.5)]
    def d(A): return f"y[{A[:,1].min():6.1f},{A[:,1].max():6.1f}] x[{A[:,0].min():5.1f},{A[:,0].max():5.1f}]" if len(A) else "-"
    print(f"{z:5.0f} rear {d(r)} | front {d(f)}")
