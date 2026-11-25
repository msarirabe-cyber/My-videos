"""screen position of the window burglar's head for frames 1-30 (for the IDIOT arrow)"""
import bpy, sys, json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2])
scn = bpy.context.scene
arm = bpy.data.objects['burglar_GLTF_created_0']
hb = [b for b in arm.pose.bones if b.name.startswith('mixamorig:Head_')][0]
out = {}
for f in range(1, 31):
    scn.frame_set(f)
    p = arm.matrix_world @ hb.head + Vector((0, 0, 0.06))
    v = world_to_camera_view(scn, scn.camera, p)
    out[f] = (round(v.x, 4), round(v.y, 4))
json.dump(out, open(sys.argv[-1], 'w'))
print(out[1], out[20])
