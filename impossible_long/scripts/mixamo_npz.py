"""Mixamo FBX (Without Skin) -> a vid2anim-style motion.npz (joint positions in metres, vid2anim axes: x = the person's
left, y up, z = the person's forward), so mocap/phone_mocap.py turns it into a clip on the CMU skeleton exactly like a
phone video:  bvenv/bin/python mixamo_npz.py -- IN.fbx OUT.npz   then   python mocap/phone_mocap.py OUT.npz --name ...
The Mixamo files stay in the project files (Adobe's terms don't allow sharing the raw files); only the converted
clip (our own BVH on the CMU skeleton) goes in mocap/clips/."""
import bpy, sys, os
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
src, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src, automatic_bone_orientation=False)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
sc = bpy.context.scene
act = arm.animation_data.action
f0, f1 = [int(round(x)) for x in act.frame_range]
fps = sc.render.fps / sc.render.fps_base
P = 'mixamorig:' if any(b.name.startswith('mixamorig:') for b in arm.pose.bones) else ''
MAP = dict(hips='Hips', spine='Spine', spine1='Spine1', chest='Spine2', neck='Neck', head='Head',
           left_arm='LeftArm', left_forearm='LeftForeArm', left_hand='LeftHand', left_middle='LeftHandMiddle1',
           left_fingers='LeftHandIndex1', left_pinky='LeftHandPinky1',
           right_arm='RightArm', right_forearm='RightForeArm', right_hand='RightHand', right_middle='RightHandMiddle1',
           right_fingers='RightHandIndex1', right_pinky='RightHandPinky1',
           left_upleg='LeftUpLeg', left_leg='LeftLeg', left_foot='LeftFoot',
           right_upleg='RightUpLeg', right_leg='RightLeg', right_foot='RightFoot')
J = {k: [] for k in MAP}
for f in range(f0, f1 + 1):
    sc.frame_set(f)
    mw = arm.matrix_world
    for k, b in MAP.items():
        pb = arm.pose.bones[P + b]
        p = mw @ pb.head
        if k == 'head':                       # head centre: halfway up the head bone
            p = mw @ (pb.head + (pb.tail - pb.head) * 0.5)
        J[k].append((p.x, p.z, -p.y))       # Blender (faces -Y, z up) -> vid2anim (x left, y up, z forward)
J = {k: np.array(v, float) for k, v in J.items()}
# sanity: the character's left hand is on +x at the start
print('frames', f0, f1, 'fps', fps, 'left hand x', J['left_hand'][0][0].round(3), 'right hand x', J['right_hand'][0][0].round(3))
root = J['hips'] - J['hips'][0]
np.savez(out, fps=np.array([fps]), root_translation=root, **{'joint_' + k: v for k, v in J.items()})
print('saved', out, flush=True)
os._exit(0)
