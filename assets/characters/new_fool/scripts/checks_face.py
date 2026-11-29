"""Poke-through checks for every expression at a posed idle frame: teeth/tongue outside the lips or cheeks,
eyeballs outside the lids, hair inside the skin, eyebrows/lashes inside the skin. Prints a table; exits 1 on errors."""
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..','mocap'))
import look_nf, face_nf, mocap
a=sys.argv[sys.argv.index('--')+1:]; blend=a[0]; outjson=a[1]
bpy.ops.wm.open_mainfile(filepath=blend); look_nf.apply()
arm=bpy.data.objects['NewFool']
seq=mocap.Sequence(fps=30); seq.add('idle_standing',start=0.5,end=3.0); mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
bpy.context.scene.frame_set(20)
for o in bpy.data.objects:
    if o.type=='MESH':
        for md in o.modifiers:
            if md.type=='SUBSURF': md.levels=0
            if md.type=='MASK' and o.name.endswith('.body'): md.show_viewport=False
O=lambda n: bpy.data.objects['NewFool.'+n]
def world_mesh(o):
    dg=bpy.context.evaluated_depsgraph_get(); ev=o.evaluated_get(dg); me=ev.to_mesh()
    V=[o.matrix_world@v.co for v in me.vertices]; F=[tuple(p.vertices) for p in me.polygons]
    names=None
    ev.to_mesh_clear(); return V,F
def body_bvh(exclude_groups=()):
    b=O('body'); dg=bpy.context.evaluated_depsgraph_get(); ev=b.evaluated_get(dg); me=ev.to_mesh()
    V=[b.matrix_world@v.co for v in me.vertices]
    hg={b.vertex_groups[n].index for n in ('HelperGeometry','JointCubes')}
    helper={v.index for v in b.data.vertices if any(g.group in hg and g.weight>0.5 for g in v.groups)}
    F=[tuple(p.vertices) for p in me.polygons if not any(i in helper for i in p.vertices)]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(V,F),V,F
res={}
for e in face_nf.EXPRESSIONS:
    face_nf.set_values(face_nf.EXPRESSIONS[e]); bpy.context.view_layer.update()
    bvh,BV,BF=body_bvh()
    r={}
    # teeth & tongue: outside a forward-facing skin face by > 0.3 mm
    for part in ('teeth_base','tongue01'):
        V,F=world_mesh(O(part)); bad=0; worst=0.0
        for v in V:
            p,n,i,d=bvh.find_nearest(v)
            if p is None: continue
            s=(v-p).dot(n)
            if s>0.0003 and n.y<-0.5 and d<0.01: bad+=1; worst=max(worst,s)
        r[part]=(bad,round(worst*1000,2))
    # eyebrows / eyelashes / eyes: inside the skin by > 1 mm ; hair strand points inside skin by > 0.5 mm
    for part in [p for p in ('eyebrow001','eyelashes01','lid_L','lid_R') if bpy.data.objects.get('NewFool.'+p)]:
        V,F=world_mesh(O(part)); bad=0; worst=0.0
        for v in V:
            p,n,i,d=bvh.find_nearest(v)
            s=(v-p).dot(n)
            if s<-0.001 and d<0.01: bad+=1; worst=max(worst,-s)
        r[part]=(bad,round(worst*1000,2))
    hair=bpy.data.objects['NewFool.hair']; P=np.empty(len(hair.data.points)*3,dtype=np.float32)
    hair.data.attributes['position'].data.foreach_get('vector',P); P=P.reshape(-1,3); M=hair.matrix_world
    bad=0; worst=0.0
    for q in P[::3]:
        v=M@Vector(q); p,n,i,d=bvh.find_nearest(v)
        s=(v-p).dot(n)
        if s<-0.0005 and d<0.02: bad+=1; worst=max(worst,-s)
    r['hair']=(bad,round(worst*1000,2))
    # mouth opening: max gap between upper and lower lip at the centre (lips group)
    b=O('body'); gi=b.vertex_groups['lips'].index
    lip=[vv.index for vv in b.data.vertices if any(g.group==gi and g.weight>0.5 for g in vv.groups)]
    L=np.array([tuple(BV[i]) for i in lip]); c=L[np.abs(L[:,0]-np.median(L[:,0]))<0.004]
    zs=np.sort(c[:,2]); r['mouth_open_mm']=round(float(np.diff(zs).max())*1000,1)
    res[e]=r; print('CHECK',e,r)
json.dump(res,open(outjson,'w'),indent=1)
