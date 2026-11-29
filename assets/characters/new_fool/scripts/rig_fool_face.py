"""Face rig for the smoothed Fool: everything is driven by custom properties on the armature `NewFool`:
blink_L, blink_R (0 open .. 1 closed), jaw (0..1 = 0..22 deg), grin (scale of the teeth grin, 1 = model),
eye_scale (1 = model), look_x / look_y (-1..1). Lids = skin-coloured domes that slide over the eye."""
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Matrix, Vector
a=sys.argv[sys.argv.index('--')+1:]; src,dst=a[0],a[1]
bpy.ops.wm.open_mainfile(filepath=src)
arm=bpy.data.objects['NewFool']; body=bpy.data.objects['NewFool.body']
PROPS={'blink_L':0.0,'blink_R':0.0,'jaw':0.0,'grin':1.0,'eye_scale':1.0,'look_x':0.0,'look_y':0.0}
for k,v in PROPS.items(): arm[k]=v
def drv(obj,path,idx,expr,props):
    fc=obj.driver_add(path,idx) if idx is not None else obj.driver_add(path); d=fc.driver; d.type='SCRIPTED'
    for p in props:
        v=d.variables.new(); v.name=p; v.type='SINGLE_PROP'; v.targets[0].id_type='OBJECT'; v.targets[0].id=arm; v.targets[0].data_path=f'["{p}"]'
    d.expression=expr
# origins of eyes and grin at their geometric centres (so scaling is about the centre)
for n in ('NewFool.eye_L','NewFool.eye_R','NewFool.grin'):
    o=bpy.data.objects[n]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    mw=o.matrix_world.copy(); bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
for n in ('NewFool.eye_L','NewFool.eye_R'):
    o=bpy.data.objects[n]
    for ax in range(3): drv(o,'scale',ax,f'{o.scale[ax]:.6f}*eye_scale',['eye_scale'])
g=bpy.data.objects['NewFool.grin']
for ax in range(3): drv(g,'scale',ax,f'{g.scale[ax]:.6f}*grin',['grin'])
# jaw
pb=arm.pose.bones['Jaw']; pb.rotation_mode='XYZ'; drv(pb,'rotation_euler',0,'radians(22)*jaw',['jaw'])
# eye look (bone local X = up/down, local Z = left/right)
for s in ('L','R'):
    pb=arm.pose.bones['Eyeball.'+s]; pb.rotation_mode='XYZ'
    conv=float(os.environ.get('EYE_CONV','6'))*(1 if s=='L' else -1)     # the model's eyes point ~6 deg outward
    drv(pb,'rotation_euler',0,'radians(20)*look_y',['look_y']); drv(pb,'rotation_euler',2,f'radians(-25)*look_x+radians({conv})',['look_x'])
# skin colour of his face from the texture
img=[n.image for m in body.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'Base' in n.image.filepath][0]
W,H=img.size; px=np.empty(W*H*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(H,W,4)
gi=body.vertex_groups['Head'].index
uv=body.data.uv_layers.active.data; cols=[]
for p in body.data.polygons:
    if all(any(gg.group==gi and gg.weight>0.9 for gg in body.data.vertices[v].groups) for v in p.vertices):
        u,v=uv[p.loop_start].uv; cols.append(px[min(H-1,int(v*H)),min(W-1,int(u*W)),:3])
c=np.median(np.array(cols),0); c=np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
lidm=bpy.data.materials.new('NewFool.lid'); lidm.use_nodes=True; b=lidm.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=0.6
print('lid colour',c)
# lids
for s,side in (('L','Left'),('R','Right')):
    eye=bpy.data.objects['NewFool.eye_'+s]
    ev=[eye.matrix_world@v.co for v in eye.data.vertices]; cen=sum(ev,Vector())/len(ev); r=max((v-cen).length for v in ev)
    rot=Matrix(((1,0,0),(0,1,0),(0,0,1))).to_4x4()      # character faces -Y: local -Y forward, +Z up
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r*1.05)
    lid=bpy.context.object; lid.name='NewFool.lid_'+s; bpy.ops.object.shade_smooth()
    bm=bmesh.new(); bm.from_mesh(lid.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z< -0.15*r*1.05],context='VERTS'); bm.to_mesh(lid.data); bm.free()
    sol=lid.modifiers.new('thick','SOLIDIFY'); sol.thickness=r*0.03; sol.offset=-1
    lid.data.materials.append(lidm)
    piv=bpy.data.objects.new('NewFool.lid_'+s+'_pivot',None); bpy.context.scene.collection.objects.link(piv)
    piv.matrix_world=Matrix.Translation(cen)@rot
    bpy.context.view_layer.update(); mw=piv.matrix_world.copy(); piv.parent=arm; piv.parent_type='BONE'; piv.parent_bone='Head'
    bpy.context.view_layer.update(); piv.matrix_world=mw
    lid.parent=piv; lid.matrix_parent_inverse.identity(); lid.matrix_basis.identity(); lid.rotation_mode='XYZ'
    p=f'blink_{s}'
    drv(lid,'rotation_euler',0,f'radians(-100+190*min(1,max(0,{p})))',[p])
    for ax in range(3): drv(lid,'scale',ax,f'1.0 if {p}>0.02 else 0.0001',[p])
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
print('SAVED',dst)
