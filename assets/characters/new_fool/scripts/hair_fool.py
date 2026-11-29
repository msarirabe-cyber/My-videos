"""Normal brown hair for the New Fool: the model's sculpted hair is coloured dark brown and covered with real
strand hair (Cycles hair curves) combed along its shape (up and back), parented to the Head bone.
Hair faces = head faces that are not skin (`nf_skin`) and not clothes, above the hairline."""
import bpy, sys, math, random, os
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index('--')+1:]; src,dst=a[0],a[1]
COUNT=int(os.environ.get('NF_HAIR_COUNT','160000'))
BASE=(0.035,0.018,0.008)
bpy.ops.wm.open_mainfile(filepath=src)
arm=bpy.data.objects['NewFool']; body=bpy.data.objects['NewFool.body']; me=body.data
skin=np.empty(len(me.polygons),np.float32); me.attributes['nf_skin'].data.foreach_get('value',skin)
gid={g.name:g.index for g in body.vertex_groups}; hg={gid[n] for n in ('Head','Eyeball.L','Eyeball.R','Jaw') if n in gid}
uv=me.uv_layers.active.data
clothes_cl={(0,1),(0,2),(0,8),(3,3),(3,4),(3,5),(4,4),(7,4)}
M=body.matrix_world
co=np.array([M@v.co for v in me.vertices])
eL=np.array(bpy.data.objects['NewFool.eye_L'].matrix_world.translation); eR=np.array(bpy.data.objects['NewFool.eye_R'].matrix_world.translation)
eyez=(eL[2]+eR[2])/2
hair=np.zeros(len(me.polygons),np.float32)
Cxy=(eL[:2]+eR[:2])/2+np.array([0,0.06])
for p in me.polygons:
    us=np.array([uv[l].uv[:] for l in p.loop_indices]).mean(0)
    if (int(us[0]*10),int(us[1]*10)) in clothes_cl: continue
    w=np.mean([sum(g.weight for g in me.vertices[i].groups if g.group in hg)/max(1e-6,sum(g.weight for g in me.vertices[i].groups)) for i in p.vertices])
    if w<=0.5: continue
    c=co[list(p.vertices)].mean(0); d=c[:2]-Cxy; d/=max(1e-6,np.linalg.norm(d)); fb=d[1]
    if skin[p.index]<=0.5 and c[2]>eyez-0.03: hair[p.index]=1          # the model's hair (+ leftover white rim)
    # normal haircut: back of the head down to the nape, sides above the ears
    nape=eyez-0.075
    line=eyez+0.035+(nape-(eyez+0.035))*max(0.0,(fb-0.05)/0.95)
    if fb>-0.35 and c[2]>line: hair[p.index]=1
headw=np.zeros(len(me.polygons))
for p in me.polygons:
    us=np.array([uv[l].uv[:] for l in p.loop_indices]).mean(0)
    if (int(us[0]*10),int(us[1]*10)) in clothes_cl: continue
    headw[p.index]=np.mean([sum(g.weight for g in me.vertices[i].groups if g.group in hg)/max(1e-6,sum(g.weight for g in me.vertices[i].groups)) for i in p.vertices])
skin_new=np.where(hair>0.5,0.0,np.where(headw>0.5,1.0,skin)).astype(np.float32)   # leftover white head faces -> skin; me.attributes['nf_skin'].data.foreach_set('value',skin_new)
if 'nf_hair' in me.attributes: me.attributes.remove(me.attributes['nf_hair'])
me.attributes.new('nf_hair','FLOAT','FACE').data.foreach_set('value',hair)
print('hair faces',int(hair.sum()))
# dark-brown base colour on the sculpted hair
for m in me.materials:
    nt=m.node_tree; n=nt.nodes; l=nt.links
    bs=[x for x in n if x.type=='BSDF_PRINCIPLED'][0]; srcs=bs.inputs['Base Color'].links[0].from_socket
    at=n.new('ShaderNodeAttribute'); at.attribute_name='nf_hair'
    mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(at.outputs['Fac'],mx.inputs['Factor']); l.new(srcs,mx.inputs['A']); mx.inputs['B'].default_value=(*BASE,1)
    l.new(mx.outputs['Result'],bs.inputs['Base Color'])
# hair surface (evaluated, smooth, rest pose)
dg=bpy.context.evaluated_depsgraph_get()
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
ev=body.evaluated_get(dg); em=ev.to_mesh()
ha=em.attributes.get('nf_hair'); hv=np.empty(len(em.polygons),np.float32); ha.data.foreach_get('value',hv)
EV=[M@v.co for v in em.vertices]
alltris=[];hairtris=[]
em.calc_loop_triangles()
for t in em.loop_triangles:
    alltris.append(t.vertices[:])
    if hv[t.polygon_index]>0.5: hairtris.append(t.vertices[:])
full=BVHTree.FromPolygons(EV,alltris); hb=BVHTree.FromPolygons(EV,hairtris)
ev.to_mesh_clear()
C=Vector(((eL+eR)/2)); C.y+=0.06
A=[];T=[]
for t in hairtris:
    a_,b_,c_=EV[t[0]],EV[t[1]],EV[t[2]]; A.append(((b_-a_).cross(c_-a_)).length/2); T.append((a_,b_,c_))
cum=np.cumsum(A); cum/=cum[-1]; rnd=random.Random(5)
lines=[]
SEG=8
for k in range(COUNT):
    a_,b_,c_=T[int(np.searchsorted(cum,rnd.random()))]; r1,r2=rnd.random(),rnd.random()
    if r1+r2>1: r1,r2=1-r1,1-r2
    p=a_+(b_-a_)*r1+(c_-a_)*r2
    loc,n,_,_=hb.find_nearest(p); n=n if n.dot(p-C)>0 else -n
    L=0.018+0.02*rnd.random()
    rel=p-C; back=max(0.0,min(1.0,(rel.y-0.01)/0.05)); low=max(0.0,min(1.0,(eyez+0.04-p.z)/0.05))
    flow=Vector((0,0.55,1.0))*(1-max(back,low))+Vector((0,0.25,-1.0))*max(back,low)+noise.noise_vector(p*30)*0.35
    sp=loc.copy(); pts=[]
    for s in range(SEG+1):
        t=s/SEG
        pts.append(sp+n*(-0.0008+0.0045*t))
        tan=(flow-n*flow.dot(n))
        if tan.length<1e-5: tan=Vector((0,1,0))
        sp=sp+tan.normalized()*(L/SEG)
        h=(full if back>0.5 or low>0.5 else hb).find_nearest(sp)     # back/side strands may hang over the edge
        if h[0] is None or h[3]>0.01: break
        sp=h[0]; n=h[1] if h[1].dot(sp-C)>0 else -h[1]
    if len(pts)<SEG+1: continue
    # never inside skin/face or poking into the face area below the hair
    ok=True
    for q in pts[2:]:
        h=full.find_nearest(q)
        if h[0] is not None:
            nn=h[1] if h[1].dot(h[0]-C)>0 else -h[1]
            if (q-h[0]).dot(nn)< -0.0002: ok=False; break
    if ok: lines.append(pts)
print('strands',len(lines))
cv=bpy.data.hair_curves.new('NewFool.hair'); cv.add_curves([SEG+1]*len(lines))
P=np.array([[tuple(q) for q in l_] for l_ in lines],dtype=np.float32).reshape(-1,3)
cv.attributes['position'].data.foreach_set('vector',P.ravel())
if 'radius' not in cv.attributes: cv.attributes.new('radius','FLOAT','POINT')
cv.attributes['radius'].data.foreach_set('value',np.tile(np.linspace(0.00016,0.00004,SEG+1),len(lines)).astype(np.float32))
ob=bpy.data.objects.new('NewFool.hair',cv); bpy.context.scene.collection.objects.link(ob)
m=bpy.data.materials.new('NewFool.hair.mat'); m.use_nodes=True; nt=m.node_tree
for x in list(nt.nodes):
    if x.type!='OUTPUT_MATERIAL': nt.nodes.remove(x)
h_=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h_.parametrization='MELANIN'
h_.inputs['Melanin'].default_value=0.8; h_.inputs['Melanin Redness'].default_value=0.35
h_.inputs['Roughness'].default_value=0.33; h_.inputs['Radial Roughness'].default_value=0.5; h_.inputs['Coat'].default_value=0.1
info=nt.nodes.new('ShaderNodeHairInfo'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=-0.06; mr.inputs['To Max'].default_value=0.06
nt.links.new(info.outputs['Random'],mr.inputs['Value']); nt.links.new(mr.outputs['Result'],h_.inputs['Random Color'])
nt.links.new(h_.outputs[0],[x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'][0].inputs['Surface'])
cv.materials.append(m)
mw=ob.matrix_world.copy(); ob.parent=arm; ob.parent_type='BONE'; ob.parent_bone='Head'
bpy.context.view_layer.update(); ob.matrix_world=mw
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print('SAVED')
