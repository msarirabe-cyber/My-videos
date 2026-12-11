"""work_base.blend -> officer.blend: look + props, height 1.80 m, outfits, face controls, joint limits.
~/bpyenv/bin/python finalize.py <work_base.blend> <officer.blend>"""
import sys, os, bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look, outfit

src, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["Officer.rig"]
look.apply(rig)
TARGET_H = 1.80


def standing_height(rig):
    pp = rig.data.pose_position; rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for n in ("Officer", "Officer.short01", "Officer.police.shoes"):
        e = bpy.data.objects[n].evaluated_get(dg); me = e.to_mesh()
        a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", a)
        a = a.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
        zs.append((a[:, 2].min(), a[:, 2].max())); e.to_mesh_clear()
    rig.data.pose_position = pp; bpy.context.view_layer.update()
    return max(z[1] for z in zs) - min(z[0] for z in zs), min(z[0] for z in zs)


outfit.set_outfit(rig, "police")
h0, _ = standing_height(rig)
rig.scale = rig.scale * (TARGET_H / h0)
bpy.context.view_layer.update()
h1, z0 = standing_height(rig)
rig.location.z -= z0
bpy.context.view_layer.update()
print("HEIGHT", round(h0, 3), "->", round(standing_height(rig)[0], 3))
rig["height_m"] = TARGET_H
if len(sys.argv) > 3 and "--nolimits" not in sys.argv:
    pass
try:
    import facectl
    facectl.install(rig)
except ImportError:
    print("no facectl yet")
try:
    import limits
    limits.install(rig)
except ImportError:
    print("no limits yet")
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("SAVED", out)
