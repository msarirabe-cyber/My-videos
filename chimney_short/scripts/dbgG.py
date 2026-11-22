import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
W = build(["s11","s16"])
j = W["J_stuck11"]
def show(t):
    bpy.context.scene.frame_set(790); bpy.context.view_layer.update()
    print(t, tuple(round(v,2) for v in j.root.location), bounds([o for o in j.meshes if not o.hide_render])[0].round(2), j.root.animation_data.action.name if j.root.animation_data and j.root.animation_data.action else None)
show("after build")
shot16(W); show("after shot16")
for fc in j.root.animation_data.action.fcurves: print("FC", fc.data_path, fc.array_index, len(fc.keyframe_points), fc.keyframe_points[0].co[:], fc.keyframe_points[-1].co[:])
print("parent", j.root.parent, j.root.matrix_world.translation)
