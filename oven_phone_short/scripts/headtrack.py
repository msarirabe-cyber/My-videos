import bpy, json, sys
from bpy_extras.object_utils import world_to_camera_view
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/oven_phone_short/build/segA.blend')
sc = bpy.context.scene; rig = bpy.data.objects['Idiot.rig']; cam = sc.camera
out = {}
for f in range(1, 46):
    sc.frame_set(f)
    hb = rig.pose.bones['Head']
    p = rig.matrix_world @ ((hb.head + hb.tail) / 2)
    v = world_to_camera_view(sc, cam, p)
    out[f] = (v.x, 1 - v.y)
json.dump(out, open('/home/user/My-videos/oven_phone_short/build/head_track.json', 'w'))
print(out[1], out[42])
