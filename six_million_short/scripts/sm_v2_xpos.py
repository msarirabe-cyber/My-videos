# six_million v2: red X positions over the hero (head top to chest) from "not" to the end, from the final scene_v2.blend.
import bpy, json, os, sys
from bpy_extras.object_utils import world_to_camera_view as w2c
bpy.ops.wm.open_mainfile(filepath='/root/sm/scene_v2.blend')
sys.path.insert(0, '/home/user/My-videos/six_million_short/scripts')
import sm_scene as S
sc = bpy.context.scene; cam = sc.camera; a = bpy.data.objects['Hero']; PB = a.pose.bones
X0 = S.T(S.AN['not_'][0]); xp = {}
top = 'mixamorig:HeadTop_End' if 'mixamorig:HeadTop_End' in PB else None
for f in range(X0, 406):
    sc.frame_set(f); W = a.matrix_world
    p = W @ (PB[top].head if top else PB['mixamorig:Head'].tail); q = W @ PB['mixamorig:Spine1'].head
    u, v = w2c(sc, cam, p), w2c(sc, cam, q); xp[f] = [[u.x, u.y], [v.x, v.y]]
json.dump({'X0': X0, 'pos': xp}, open('/home/claude/work/v2/xpos.json', 'w'))
print('XP', X0, top, xp[X0], xp[405], flush=True)
os._exit(0)
