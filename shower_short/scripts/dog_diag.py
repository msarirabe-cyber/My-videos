import bpy, sys, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); import dog
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/assets/animals/german_shepherd/german_shepherd_rigged.blend")
arm=bpy.data.objects['DogRig']; meshes=[o for o in bpy.data.objects if o.type=='MESH']
d=dog.Dog(arm,seed=1); n=150; tr=dog.Track(n); tr.path([(0,0,0),(50,0,-1.6),(60,0,-1.7),(149,0,-1.7)]); tr.key('sit',[(65,0),(95,1),(149,1)])
d.animate(tr,1); print("err",d.err)
for f in (85,140):
    bpy.context.scene.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        e=o.evaluated_get(dg); me=e.to_mesh(); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        low=np.where(co[:,2]<-0.005)[0]; cnt={}
        for i in low:
            v=o.data.vertices[i]
            if v.groups:
                g=max(v.groups,key=lambda g:g.weight); nm=o.vertex_groups[g.group].name; cnt.setdefault(nm,[]).append(co[i,2])
        print(f,o.name,{k:(len(v),round(min(v),3)) for k,v in cnt.items()}); e.to_mesh_clear()
    for b in ('pelvis','thigh.L','shin.L','hock.L','paw_h.L','tail1','tail2','tail4'):
        print('  ',b,[round(x,3) for x in arm.pose.bones[b].head],[round(x,3) for x in arm.pose.bones[b].tail])
