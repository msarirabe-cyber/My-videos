"""screen position (0..1, from top-left) of his face in shot 1, for the IDIOT arrow -> build/head_track.json"""
import sys, json; sys.path.insert(0, '/home/user/My-videos/microwave_short/scripts')
from shots import *
from bpy_extras.object_utils import world_to_camera_view
W, cam, out = build('A', (180, 320), 1)
arm = bpy.data.objects['Fool']
sc = bpy.context.scene
d = {}
for f in range(1, 46):
    sc.frame_set(f)
    hb = arm.pose.bones['Head']
    p = arm.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.45)
    v = world_to_camera_view(sc, cam, p)
    d[f] = (v.x, 1 - v.y)
json.dump(d, open(VID + '/build/head_track.json', 'w'))
print('HT', d[1], d[20], d[45])
