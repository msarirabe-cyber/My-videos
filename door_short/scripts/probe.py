import bpy,sys,numpy as np
sys.path.insert(0,'/home/user/My-videos/mocap'); import mocap
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/user/My-videos/assets/characters/teen_boy/source/protagonist.fbx')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
top=arm
while top.parent: top=top.parent
print('bones',[b.name for b in arm.data.bones][:12])
for c in ['pass_object','surprised']:
    seq=mocap.Sequence().add(c)
    r=mocap.apply(arm,seq,at=(0,0),heading=0)
    P=mocap.target_fk(r.T,r.M,r.hips); h=r.T.map['RightHand']; l=r.T.map['LeftHand']
    for f in range(0,len(P),10): print(c,f,np.round(P[f,h],2),np.round(P[f,l],2),np.round(r.hips[f],2))
z=[ (o.name, o.dimensions[:]) for o in bpy.data.objects if o.type=='MESH']
print(z)
