import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
import numpy as np, bmesh
fresh()
new,mats=sets._import(sets.ASSETS+"/buildings/suburban_house/Suburban_House.usdz","house")
root=sets._root(new,"house",0.012,rot_z=-math.radians(11.627))
mn,mx=sets.bounds(new); print("BOUNDS",mn.round(2),mx.round(2))
def parts(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.05); bm.verts.ensure_lookup_table()
    seen=set(); out=[]; M=o.matrix_world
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
    if o.type=='MESH' and ('Misc' in o.name or 'Inside' in o.name or 'Siding' in o.name):
        ps=parts(o); print("OBJ",o.name,len(ps))
        for n,a_,b_ in sorted(ps,key=lambda p:-p[0])[:70]:
            print("  ",n,a_,b_, (b_-a_).round(2))
