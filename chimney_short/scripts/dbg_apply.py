import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from chars import *
reset()
for k, fz in ((0, 0.0), (1, 10.0)):
    c = make_jesse() if k == 0 else make_jesse()
    seq = mocap.Sequence(30); seq.add("idle", 0.5, 2.0)
    res = mocap.apply(c.arm, seq, start_frame=1, at=(7.0, 1.2), heading=-90, floor_z=fz)
    bpy.context.scene.frame_set(10)
    print(k, "hips world", c.arm.matrix_world @ c.bones["Hips"].head, "res.hips", res.hips[9], "arm mw t", c.arm.matrix_world.translation, "root", c.root.name, c.root.location)
    print("  arm parent", c.arm.parent.name if c.arm.parent else None, "action", c.arm.animation_data.action.name)
