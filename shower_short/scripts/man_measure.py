import bpy, sys, numpy as np
R="/home/user/My-videos/assets/"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=R+"characters/muscular_man/source/Surprised_Stretch_0418080342_texture_obj/Surprised_Stretch_0418080342_texture.obj")
o=[x for x in bpy.data.objects if x.type=='MESH'][0]
co=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
mw=np.array(o.matrix_world); P=co@mw[:3,:3].T+mw[:3,3]
s=1.8/(P[:,2].max()-P[:,2].min()); P=(P-[0,0,P[:,2].min()])*s
print("scale",s,"bounds",P.min(0),P.max(0))
print("-- z slices: z, xmin,xmax, ymin,ymax, [left-leg cx,cy,w] gap")
for z in np.arange(0.02,1.80,0.04):
    m=np.abs(P[:,2]-z)<0.012; Q=P[m]
    body=Q[np.abs(Q[:,0])<0.30]
    if len(body)==0: continue
    L=body[body[:,0]>0]; xs=np.sort(body[:,0]); gap=np.diff(xs).max()
    print(f"{z:.2f} n={len(Q):4d} x[{Q[:,0].min():.3f},{Q[:,0].max():.3f}] body x[{body[:,0].min():.3f},{body[:,0].max():.3f}] y[{body[:,1].min():.3f},{body[:,1].max():.3f}] Lc=({L[:,0].mean():.3f},{L[:,1].mean():.3f}) gap={gap:.3f}")
print("-- x slices (left arm, x>0): x, n, cy, cz, ry, rz")
for x in np.arange(0.10,P[:,0].max(),0.03):
    m=(np.abs(P[:,0]-x)<0.01)&(P[:,2]>1.0); Q=P[m]
    if len(Q)==0: continue
    print(f"{x:.2f} n={len(Q):4d} y[{Q[:,1].min():.3f},{Q[:,1].max():.3f}] z[{Q[:,2].min():.3f},{Q[:,2].max():.3f}] c=({Q[:,1].mean():.3f},{Q[:,2].mean():.3f})")
np.save("/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/manP.npy",P)
# loose parts?
import bmesh
bm=bmesh.new(); bm.from_mesh(o.data); 
seen=set(); comps=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; seen.add(v.index); n=0
    while st:
        a=st.pop(); n+=1
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    comps.append(n)
print("components",sorted(comps,reverse=True)[:10],len(comps)); print("faces",len(o.data.polygons))
