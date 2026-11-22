import sys, bpy, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); sys.path.insert(0,"/home/user/My-videos/mocap")
import cast, mocap, acting
bpy.ops.wm.read_factory_settings(use_empty=True)
root,home,hm,by=cast.load_mrman('homeowner')
seq=mocap.Sequence(fps=30); seq.add('argue',start=1.6,end=3.0)
r=acting.apply_at(home,seq,(2.05,0.02),-90)
bpy.context.scene.frame_set(5)
def w(n):
    b=[b.name for b in home.data.bones if n in b.name][0]; return [round(x,2) for x in (home.matrix_world@home.pose.bones[b].head)]
print("POS hips",w('Hips'),"res",r.hips[4].round(2),"toeL",w('LeftToeBase'),"toeR",w('RightToeBase'),"head",w('Head_'))
acting.phone_to_ear(home,r,'Left',np.ones(len(r.M))); bpy.context.scene.frame_set(5)
print("POS2 hips",w('Hips'),"handL",w('LeftHand_'),"head",w('Head_'))
tim,_=cast.load_timothy('towel'); r=acting.apply_at(tim,seq,(0.5,-0.2),-62); bpy.context.scene.frame_set(5)
print("TIM",[round(x,2) for x in tim.matrix_world@tim.pose.bones['mixamorig:Hips'].head],[round(x,2) for x in tim.matrix_world@tim.pose.bones['mixamorig:LeftToeBase'].head],[round(x,2) for x in tim.matrix_world@tim.pose.bones['mixamorig:LeftFoot'].head])
