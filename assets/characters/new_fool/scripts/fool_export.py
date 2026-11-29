"""Export The Fool's smoothed head surface (Catmull-Clark x2), UVs, eye spheres and head frame to npz."""
import bpy, numpy as np, sys
from mathutils import Vector
out=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","the_fool")+"/source/The Fool Character Model.fbx")
for o in bpy.data.objects:
    if o.animation_data: o.animation_data_clear()
arm=bpy.data.objects['metarig']
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
lp=bpy.data.objects['LP']
# keep only the head/neck region to keep it light
md=lp.modifiers.new('ss','SUBSURF'); md.levels=2; md.uv_smooth='PRESERVE_BOUNDARIES'
dg=bpy.context.evaluated_depsgraph_get(); ev=lp.evaluated_get(dg); me=ev.to_mesh()
me.calc_loop_triangles()
V=np.array([lp.matrix_world@v.co for v in me.vertices])
uvl=me.uv_layers.active.data
T=[];UV=[]
for t in me.loop_triangles:
    if V[list(t.vertices),2].min()<2.8: continue
    T.append(t.vertices[:]); UV.append([uvl[l].uv[:] for l in t.loops])
T=np.array(T); UV=np.array(UV)
def bone(n): b=arm.data.bones[n]; return np.array(arm.matrix_world@b.head_local), np.array(arm.matrix_world@b.tail_local)
eyes={}
for n,side in (('Sphere','R'),('Sphere.001','L')):
    o=bpy.data.objects[n]; c=np.array([o.matrix_world@v.co for v in o.data.vertices]); cen=c.mean(0); eyes[side]=(cen,np.linalg.norm(c-cen,axis=1).max())
hh,ht=bone('spine.006')
extra={}
for n,side in (('Sphere','R'),('Sphere.001','L')):
    o=bpy.data.objects[n]; mw=o.matrix_world; cen=eyes[side][0]
    for mat in ('Iris','Pupil'):
        idx=[i for i,m in enumerate(o.data.materials) if m and mat in m.name]
        fc=np.array([mw@p.center for p in o.data.polygons if p.material_index in idx])
        dirs=fc-cen; dirs/=np.linalg.norm(dirs,axis=1)[:,None]; mdir=dirs.mean(0); mdir/=np.linalg.norm(mdir)
        ang=np.degrees(np.arccos(np.clip(dirs@mdir,-1,1))).max()
        extra[f'{side}_{mat}_dir']=mdir; extra[f'{side}_{mat}_ang']=ang
tz=bpy.data.objects['Sphere.002']; extra['teethV']=np.array([tz.matrix_world@v.co for v in tz.data.vertices]); extra['teethF']=np.array([p.vertices[:] for p in tz.data.polygons if len(p.vertices)==3]+[ (p.vertices[0],p.vertices[2],p.vertices[3]) for p in tz.data.polygons if len(p.vertices)==4]+[(p.vertices[0],p.vertices[1],p.vertices[2]) for p in tz.data.polygons if len(p.vertices)==4])
print({k:v for k,v in extra.items() if 'ang' in k or 'dir' in k})
np.savez(out,V=V,T=T,UV=UV,eyeR=eyes['R'][0],eyeL=eyes['L'][0],eyerad=eyes['R'][1],head_h=hh,head_t=ht,**extra)
print('saved',V.shape,T.shape,eyes)
