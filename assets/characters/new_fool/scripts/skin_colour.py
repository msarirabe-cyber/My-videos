"""Give the New Fool natural skin colour: faces of the body mesh that are skin (head/jaw/neck/hands weights, not the
hair UV strip, not the clothes UV islands) get a face attribute `nf_skin`; the material multiplies the white texture's
shading by a skin tone there. Lids get the same tone."""
import bpy, sys, numpy as np
a=sys.argv[sys.argv.index('--')+1:]; src,dst=a[0],a[1]
SKIN=(0.80,0.50,0.38)      # linear, light natural skin
bpy.ops.wm.open_mainfile(filepath=src)
body=bpy.data.objects['NewFool.body']; me=body.data
gid={g.name:g.index for g in body.vertex_groups}
skin_groups={gid[n] for n in ('Head','Jaw','Neck','spine.005','hand.L','hand.R','Eyeball.L','Eyeball.R') if n in gid}
clothes_cl={(0,1),(0,2),(0,8),(3,3),(3,4),(3,5),(4,4),(7,4)}
uv=me.uv_layers.active.data
vw=np.zeros(len(me.vertices))
for v in me.vertices:
    vw[v.index]=sum(g.weight for g in v.groups if g.group in skin_groups)/max(1e-6,sum(g.weight for g in v.groups))
# hair vs face share one texture strip -> split by a hairline height around the head (rest pose, metres)
from mathutils import Vector
M=body.matrix_world
co=np.array([M@v.co for v in me.vertices])
eL=bpy.data.objects['NewFool.eye_L'].matrix_world.translation; eR=bpy.data.objects['NewFool.eye_R'].matrix_world.translation
C=(np.array(eL)+np.array(eR))/2; C[1]+=0.06
HL_FRONT,HL_SIDE,HL_BACK=[float(x) for x in __import__('os').environ.get('NF_HAIRLINE','1.699,1.696,1.676').split(',')]
THROAT_Z=float(__import__('os').environ.get('NF_THROAT','1.43'))
vt=np.zeros(len(me.vertices)); s2={gid[n] for n in ('Spine2','Neck','Head','spine.005') if n in gid}
for v in me.vertices: vt[v.index]=sum(g.weight for g in v.groups if g.group in s2)/max(1e-6,sum(g.weight for g in v.groups))
mask=np.zeros(len(me.polygons),np.float32)
for p in me.polygons:
    us=np.array([uv[l].uv[:] for l in p.loop_indices]).mean(0)
    if (int(us[0]*10),int(us[1]*10)) in clothes_cl: continue
    c=co[list(p.vertices)].mean(0)
    throat=c[2]>THROAT_Z and np.mean([vt[i] for i in p.vertices])>0.5
    if np.mean([vw[i] for i in p.vertices])<=0.5 and not throat: continue
    d=c[:2]-C[:2]; d/=max(1e-6,np.linalg.norm(d))
    fb=d[1]          # -1 front ... +1 back
    H=HL_SIDE+(HL_FRONT-HL_SIDE)*max(0,-fb)+(HL_BACK-HL_SIDE)*max(0,fb)
    if c[2]<H: mask[p.index]=1.0
if 'nf_skin' in me.attributes: me.attributes.remove(me.attributes['nf_skin'])
me.attributes.new('nf_skin','FLOAT','FACE').data.foreach_set('value',mask)
print('skin faces',int(mask.sum()),'of',len(mask))
for m in me.materials:
    if not m or not m.use_nodes: continue
    nt=m.node_tree; n=nt.nodes; l=nt.links
    bs=[x for x in n if x.type=='BSDF_PRINCIPLED'][0]
    src_s=bs.inputs['Base Color'].links[0].from_socket
    bw=n.new('ShaderNodeRGBToBW'); l.new(src_s,bw.inputs[0])
    mr=n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=0.0; mr.inputs['From Max'].default_value=0.75
    mr.inputs['To Min'].default_value=0.0; mr.inputs['To Max'].default_value=1.0; l.new(bw.outputs[0],mr.inputs['Value'])
    tint=n.new('ShaderNodeMix'); tint.data_type='RGBA'; tint.blend_type='MULTIPLY'; tint.inputs['Factor'].default_value=1.0
    tint.inputs['A'].default_value=(*SKIN,1)
    cc=n.new('ShaderNodeCombineColor')
    for ch in ('Red','Green','Blue'): l.new(mr.outputs['Result'],cc.inputs[ch])
    l.new(cc.outputs[0],tint.inputs['B'])
    at=n.new('ShaderNodeAttribute'); at.attribute_name='nf_skin'
    mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(at.outputs['Fac'],mx.inputs['Factor']); l.new(src_s,mx.inputs['A']); l.new(tint.outputs['Result'],mx.inputs['B'])
    l.new(mx.outputs['Result'],bs.inputs['Base Color'])
    if 'Subsurface Weight' in bs.inputs:
        sw=n.new('ShaderNodeMath'); sw.operation='MULTIPLY'; l.new(at.outputs['Fac'],sw.inputs[0]); sw.inputs[1].default_value=0.15
        l.new(sw.outputs[0],bs.inputs['Subsurface Weight']); bs.inputs['Subsurface Radius'].default_value=(1.0,0.25,0.12); bs.inputs['Subsurface Scale'].default_value=0.01
lid=bpy.data.materials.get('NewFool.lid')
if lid: lid.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(SKIN[0]*0.85,SKIN[1]*0.85,SKIN[2]*0.85,1)
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print('SAVED')
