import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
s = reset()
objs = import_gltf(os.path.join(A, sys.argv[1], 'scene.gltf'))
arm = [o for o in objs if o.type == 'ARMATURE'][0]
arm.animation_data.action = None
for pb in arm.pose.bones: pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0)
s.frame_set(1)
for b in arm.pose.bones:
    if any(k in b.name for k in ['Hips','Spine','Neck','Head_','Arm','ForeArm','Hand_','LeftHand_','RightHand_','HandIndex1','HandIndex2','HandThumb1','HandThumb2','UpLeg','Leg_','Foot','Shoulder']):
        h=arm.matrix_world@b.head; t=arm.matrix_world@b.tail; M=(arm.matrix_world@b.matrix).to_3x3()
        print(f"{b.name:32s} head {tuple(round(x,3) for x in h)} tail {tuple(round(x,3) for x in t)} X {tuple(round(x,2) for x in M.col[0])} Z {tuple(round(x,2) for x in M.col[2])} rot {b.rotation_mode}")
for o in objs:
    if o.type=='MESH': print(o.name, o.data.materials[0].name, len(o.vertex_groups), [m.type for m in o.modifiers])
