import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; from rig import upd
reset()
for kind, act in (("mr","mixamo.com"),("manager","walking")):
    c = load_char(kind, kind)
    a = [x for n,x in c.actions.items() if n.startswith(act)][0]
    c.arm.animation_data_create(); c.arm.animation_data.action = a
    try: c.arm.animation_data.action_slot = a.slots[0]
    except Exception as e: print("slot", e)
    fr = a.frame_range; print(kind, act, fr, "fps", bpy.context.scene.render.fps)
    for f in range(int(fr[0]), int(fr[1])+1, 3):
        bpy.context.scene.frame_set(f)
        h = c.arm.matrix_world @ c.bones["Hips"].head
        lf = c.arm.matrix_world @ c.bones["LeftFoot"].head; rf = c.arm.matrix_world @ c.bones["RightFoot"].head
        print(f, "hips", tuple(round(v,3) for v in h), "L", tuple(round(v,3) for v in lf), "R", tuple(round(v,3) for v in rf))
