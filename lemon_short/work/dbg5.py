import bpy, sys, math
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/lemon_short/work/film.blend")
arm = [o for o in bpy.data.collections["C_wheeler"].objects if o.type == "ARMATURE"][0]
act = arm.animation_data.action
cb = act.layers[0].strips[0].channelbag(act.slots[0])
bn = "mixamorig:LeftHandIndex2_9"
for fc in cb.fcurves:
    if bn in fc.data_path: print(fc.data_path, fc.array_index, [round(k.co[1], 3) for k in fc.keyframe_points[:5]])
pb = arm.pose.bones[bn]; print("constraints", [(c.type, getattr(c, "subtarget", None)) for c in pb.constraints], "scale", list(pb.scale), pb.rotation_mode)
for b in arm.pose.bones:
    if b.constraints: print(b.name, [(c.type, getattr(c, "subtarget", "")) for c in b.constraints][:3])
