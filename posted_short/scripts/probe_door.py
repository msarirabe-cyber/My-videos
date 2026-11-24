from lib import *
bpy.ops.wm.read_factory_settings(use_empty=True)
e,new=import_usd(A+"buildings/suburban_shabby_house/Suburban_shabby_house.usdz",0.027)
for o in new:
    if o.type!='MESH': continue
    me=o.data; uv=me.uv_layers[0].data
    sel=[]
    for p in me.polygons:
        us=[uv[l].uv for l in p.loop_indices]
        if all(u.x>0.84 and u.y>0.64 for u in us): sel.append(p)
    if sel:
        pts=np.array([o.matrix_world@me.vertices[v].co for p in sel for v in p.vertices])
        print(o.name,len(sel),pts.min(0).round(2),pts.max(0).round(2))
        # cluster by position
        cs=np.array([np.array(o.matrix_world@p.center) for p in sel]).round(1)
        u,c=np.unique(cs[:,:2].round(0),axis=0,return_counts=True); print(u,c)
