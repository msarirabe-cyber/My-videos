"""height (soles -> top of head / hair) and body landmarks in rest pose. python measure.py -- file.blend"""
import bpy, sys, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
rig = bpy.data.objects["Woman.rig"]; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
def z(o):
    e = o.evaluated_get(dg); me = e.to_mesh()
    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
    c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]; e.to_mesh_clear()
    return c
B = z(bpy.data.objects["Woman"]); H = z(bpy.data.objects["Woman.bob02"])
print("body z", B[:,2].min(), B[:,2].max(), "hair top", H[:,2].max(), "hair bottom", H[:,2].min())
for o in bpy.data.objects:
    if "shoes" in o.name and not o.hide_render: print(o.name, z(o)[:,2].min())
W = rig.matrix_world
for b in ["Hips","Head","LeftArm","RightArm","LeftForeArm","LeftHand","LeftUpLeg","LeftLeg","LeftFoot","Neck"]:
    print(b, tuple(round(x,3) for x in W @ rig.data.bones[b].head_local))
print("head top body", B[:,2].max())
