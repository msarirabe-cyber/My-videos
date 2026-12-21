"""Mixamo FBX (Without Skin, 30 fps) -> BVH in mocap/clips/ (Y-up, frame 0 = the rig's T-pose rest), so the clips
run through the same mocap.Sequence / mocap.apply retargeting as the CMU clips.
usage: python mixamo_to_bvh.py -- <in.fbx> <clip_name>"""
import bpy, sys, os, math
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]; src, name = a[0], a[1]
OUT = os.environ.get('OUT', '/home/user/My-videos/mocap/clips')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.fbx(filepath=src, automatic_bone_orientation=False)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for o in list(bpy.data.objects):
    if o.type == 'MESH': bpy.data.objects.remove(o)
act = arm.animation_data.action
for b in arm.data.bones:                       # 'mixamorig:LeftArm' -> 'LeftArm' (the CMU clips' names)
    b.name = b.name.split(':')[-1]
f0, f1 = (int(round(x)) for x in act.frame_range)
sc.render.fps = 30
# shift the clip one frame later and put the rest (T-pose) on the first frame
for fc in act.fcurves:
    for kp in fc.keyframe_points:
        kp.co.x += 1; kp.handle_left.x += 1; kp.handle_right.x += 1
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    pb.keyframe_insert('rotation_quaternion', frame=f0); pb.keyframe_insert('location', frame=f0)
# Y-up like the CMU files
arm.matrix_world = Matrix.Rotation(math.radians(-90), 4, 'X') @ arm.matrix_world
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
sc.frame_start, sc.frame_end = f0, f1 + 1
os.makedirs(OUT, exist_ok=True)
p = os.path.join(OUT, name + '.bvh')
bpy.ops.export_anim.bvh(filepath=p, frame_start=f0, frame_end=f1 + 1, rotate_mode='NATIVE', root_transform_only=False)
print('BVH', p, 'frames', f1 + 2 - f0, 'secs %.2f' % ((f1 + 1 - f0) / 30.0), flush=True)
sys.stdout.flush(); os._exit(0)
