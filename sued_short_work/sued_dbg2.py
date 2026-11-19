import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_chars import *
from sued_anim import *
arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
print('BODY', B.H0, B.thz, B.l1, B.l2, B.ank, B.foot_len, B.hip_w)
b=arm.data.bones
for n in ('hips','thigh.L','shin.L','foot.L'): print('BONE', n, b[n].head_local, b[n].tail_local)
st = plan_walk(lambda s: Vector((0, -s * 5.0, 0)), 0.0, 4.0)
for g in (1, 13, 20, 26, 40):
    pose_frame(B, st, (g-1)/30, frame=g); bpy.context.view_layer.update()
    print('F', g, 'hip', B.track[g][0], 'thigh', P.bone_world_head('thigh.L'), 'knee', P.bone_world_head('shin.L'), 'ankle', P.bone_world_head('foot.L'), st.foot('L',(g-1)/30,B)[0])
