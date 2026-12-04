import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sb import *
import sb
bpy.ops.wm.read_factory_settings(use_empty=True)
arm, meshes, objs = load_man(); sb._rest(arm)
P = sb._body_pts(meshes); print('P', P.min(0), P.max(0), len(P))
for b in ('Stomach', 'Chest', 'Head', 'Thigh_L', 'Thigh_R', 'Calf_L', 'Calf_R', 'Foot_L', 'Foot_R', 'Arm_L', 'Wrist_L'):
    pb = arm.pose.bones[b]; print(b, tuple(round(x, 3) for x in arm.matrix_world @ pb.head), tuple(round(x, 3) for x in arm.matrix_world @ pb.tail))
print('ARM', arm.matrix_world, [o.name for o in objs], [(o.name, o.parent.name if o.parent else None) for o in objs])
os._exit(0)
