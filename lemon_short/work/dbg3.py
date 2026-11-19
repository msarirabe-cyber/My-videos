import bpy, sys, math
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/lemon_short/work/film.blend")
sc = bpy.context.scene
for cn in ("wheeler", "teller1", "teller2", "cop1", "cop2", "sci1", "sci2", "viewer"):
    arm = [o for o in bpy.data.collections["C_" + cn].objects if o.type == "ARMATURE"][0]
    act = arm.animation_data.action
    bad = {}
    for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
        for k in fc.keyframe_points:
            if math.isnan(k.co[1]): bad.setdefault(fc.data_path.split('"')[1], []).append(int(k.co[0]))
    print(cn, {b: (min(v), max(v), len(v)) for b, v in bad.items()})
