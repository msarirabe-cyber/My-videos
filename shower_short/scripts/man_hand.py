import bpy, sys, numpy as np, json
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); import rutil
R="/home/user/My-videos/assets/"; OUT="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=R+"characters/muscular_man/source/Surprised_Stretch_0418080342_texture_obj/Surprised_Stretch_0418080342_texture.obj")
o=[x for x in bpy.data.objects if x.type=='MESH'][0]
me=o.data
co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
mw=np.array(o.matrix_world); P=co@mw[:3,:3].T+mw[:3,3]
s=1.8/(P[:,2].max()-P[:,2].min()); zmin=P[:,2].min(); P=(P-[0,0,zmin])*s
o.matrix_world=__import__('mathutils').Matrix.Translation((0,0,-zmin*s))@__import__('mathutils').Matrix.Scale(s,4)@o.matrix_world
E=np.empty(len(me.edges)*2,dtype=np.int32); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2)
def hand(sign):
    wrist=np.array([sign*0.645,0.005,1.172])
    d=np.linalg.norm(P-wrist,axis=1)
    hm=(P[:,0]*sign>0.645)
    idx=np.where(hm)[0]; bw=0.012
    b=np.full(len(P),-1); b[idx]=(d[idx]/bw).astype(int)
    # union-find within same bin
    par=np.arange(len(P))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for a,c in E:
        if b[a]>=0 and b[a]==b[c]: par[f(a)]=f(c)
    comp={}
    for i in idx: comp.setdefault((b[i],f(i)),[]).append(i)
    # links between comps in adjacent bins
    nxt={k:set() for k in comp}; prv={k:set() for k in comp}
    for a,c in E:
        if b[a]>=0 and b[c]>=0 and abs(b[a]-b[c])==1:
            ka=(b[a],f(a)); kc=(b[c],f(c))
            if b[a]<b[c]: nxt[ka].add(kc); prv[kc].add(ka)
            else: nxt[kc].add(ka); prv[ka].add(kc)
    tips=[k for k in comp if not nxt[k] and len(comp[k])>3]
    res=[]
    for t in tips:
        chain=[t]; k=t
        while True:
            p=list(prv[k])
            if len(p)!=1: break
            p=p[0]
            if len(nxt[p])!=1: break
            chain.append(p); k=p
        pts=[P[comp[c]].mean(0) for c in chain]
        tipv=P[comp[t]][np.argmax(d[comp[t]])]
        if len(chain)>=3:
            res.append(dict(tip=tipv.tolist(), base=pts[-1].tolist(), n=len(chain), mid=[p.tolist() for p in pts], rad=float(np.mean([np.linalg.norm(P[comp[c]]-P[comp[c]].mean(0),axis=1).mean() for c in chain]))))
    return res
out={'L':hand(1),'R':hand(-1)}
for k in out:
    print(k)
    for r in sorted(out[k],key=lambda r:-r['tip'][2]): print(' tip',np.round(r['tip'],3),'base',np.round(r['base'],3),'bins',r['n'],'rad',round(r['rad'],4))
json.dump(out,open(OUT+"hand.json","w"))
rutil.setup((640,640)); rutil.sun()
rutil.cam((0.75,-0.8,1.15),(0.75,0,1.15),60); rutil.render(OUT+"handL_front.png")
rutil.look(bpy.context.scene.camera,(0.75,0.0,2.0),(0.75,0,1.15)); rutil.render(OUT+"handL_top.png")
rutil.look(bpy.context.scene.camera,(0,-0.9,1.62),(0,0,1.62)); rutil.render(OUT+"face.png")
rutil.look(bpy.context.scene.camera,(0.6,-0.9,0.3),(0.1,0,0.1)); rutil.render(OUT+"feet.png")
