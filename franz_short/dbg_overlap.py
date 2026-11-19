import bpy, sys
sys.path.insert(0, "/home/user/franz_work")
import lib_shot as S, lib_anim as A
blend, frame, a_pref, b_names = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=blend)
bpy.context.scene.frame_set(int(frame))
Aobjs = [o for o in bpy.data.objects if o.name.startswith(a_pref) and o.type in ('MESH','CURVE')]
Bobjs = [o for o in bpy.data.objects if o.name.startswith(tuple(b_names.split(","))) and o.type in ('MESH','CURVE')]
for r in S.overlap_detail(Aobjs, Bobjs): print("OVL", r)
