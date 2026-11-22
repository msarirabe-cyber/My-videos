import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
import numpy as np, bmesh
fresh()
new,mats=sets._import(sets.ASSETS+"/buildings/suburban_house/Suburban_House.usdz","house")
g=[o for o in new if 'Glass' in o.name][0]
me=g.data; mw=np.array(g.matrix_world)
co=np.array([v.co for v in me.vertices])@mw[:3,:3].T+mw[:3,3]
angs=[]
for p in me.polygons:
    v=co[list(p.vertices)]; 
    for i in range(len(v)):
        e=v[(i+1)%len(v)]-v[i]
        if abs(e[2])<1 and np.linalg.norm(e[:2])>20: angs.append(math.degrees(math.atan2(e[1],e[0]))%90)
print("ANGS",np.round(angs,2))
a=np.median([x if x<45 else x-90 for x in angs]); print("ANGLE",a)
root=sets._root(new,"house",0.01,rot_z=-math.radians(a))
mn,mx=sets.bounds(new); print("BOUNDS",mn.round(2),mx.round(2))
def parts(o,minv=4):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    seen=set(); out=[]
    M=o.matrix_world
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; seen.add(v.index); idx=[]
        while st:
            x=st.pop(); idx.append(x)
            for e in x.link_edges:
                y=e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        P=np.array([M@x.co for x in idx]); out.append((len(idx),P.min(0).round(2),P.max(0).round(2)))
    return out
for o in new:
    if o.type=='MESH':
        ps=parts(o); print("OBJ",o.name,len(ps))
        for n,a_,b_ in sorted(ps,key=lambda p:-p[0])[:60]:
            print("  ",n,a_,b_)
