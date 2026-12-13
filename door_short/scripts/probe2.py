import bpy,sys,numpy as np
sys.path.insert(0,'/home/user/My-videos/mocap'); import mocap
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/user/My-videos/assets/characters/teen_boy/source/protagonist.fbx')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
for c in ['buy_handover','point','pay_handover','place_object']:
    r=mocap.apply(arm,mocap.Sequence().add(c),at=(0,0),heading=0)
    P=mocap.target_fk(r.T,r.M,r.hips)
    for side in ('RightHand','LeftHand'):
        h=P[:,r.T.map[side]]; fwd=-(h[:,1]-r.hips[:,1])
        i=int(np.argmax(fwd*(h[:,2]>0.95)))
        print(c,side,'n',len(P),'best f',i,'fwd',round(fwd[i],2),'pos',np.round(h[i],2),'hips',np.round(r.hips[i],2), 'fwd series',np.round(fwd[::15],2))
import os; os._exit(0)
