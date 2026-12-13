import bpy,sys,numpy as np
sys.path.insert(0,'/home/user/My-videos/mocap'); import mocap
bpy.ops.import_scene.fbx(filepath='/home/user/My-videos/assets/characters/teen_boy/source/protagonist.fbx')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
for c,a,b in [('surprised',3.0,6.0),('scared',0,8)]:
    r=mocap.apply(arm,mocap.Sequence().add(c,a,b),at=(0,0),heading=0)
    P=mocap.target_fk(r.T,r.M,r.hips); H=r.T.map['Head']; RH=r.T.map['RightHand']; LH=r.T.map['LeftHand']
    # facing: from hips orientation: use shoulders
    ls=P[:,r.T.map['LeftArm']]; rs=P[:,r.T.map['RightArm']]
    for f in range(0,len(P),6):
        d=ls[f]-rs[f]; fwd=np.array([-d[1],d[0]]) # facing dir (perp)
        print(c,round(a+f/30,2),'hips',np.round(r.hips[f,:2],2),'face',np.round(fwd/np.linalg.norm(fwd),2),'hands z',round(P[f,RH,2],2),round(P[f,LH,2],2))
import os;os._exit(0)
