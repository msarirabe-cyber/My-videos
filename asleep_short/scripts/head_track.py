"""screen positions (0-1, y up) of the burglar's head per frame, for the Zzz / heart overlays:
python head_track.py <scene.blend> <out.json>"""
import bpy, sys, json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2])
scn = bpy.context.scene
F = lambda t: int(round(t * 30)) + 1
# which burglar copy is on screen: flash-forward sleeper, the love-struck one, the couch sleeper
ranges = {'zzz1': ('burglar_GLTF_created_0.001', 2.1, 3.85),
          'hearts': ('burglar_GLTF_created_0.003', 7.36, 8.5),
          'zzz2': ('burglar_GLTF_created_0.004', 10.6, 13.14)}
out = {}
for key, (arm_name, t0, t1) in ranges.items():
    arm = bpy.data.objects[arm_name]
    hb = [b for b in arm.pose.bones if b.name.startswith('mixamorig:Head_')][0]
    d = {}
    for f in range(F(t0), F(t1) + 1):
        scn.frame_set(f)
        m = arm.matrix_world @ hb.matrix
        top = m @ Vector((0, hb.length * 1.0, 0))
        v = world_to_camera_view(scn, scn.camera, top)
        c = world_to_camera_view(scn, scn.camera, m.translation)
        d[f] = (round(v.x, 4), round(v.y, 4), round(c.x, 4), round(c.y, 4), round(v.z, 3))
    out[key] = d
json.dump(out, open(sys.argv[-1], 'w'))
for k, d in out.items():
    ks = sorted(d); print(k, d[ks[0]], d[ks[len(ks) // 2]], d[ks[-1]])
