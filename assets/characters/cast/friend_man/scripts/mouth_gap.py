"""measure the lip opening (cm) of every expression preset: rays from in front of the mouth centre line;
the opening = vertical extent of rays that go >8 mm deeper than the lip surface."""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import fm_tools, face, face_friend
from safebvh import world_bvh
from mathutils import Vector
rig = fm_tools.rig()
units = face.load_units()
body = bpy.data.objects["FriendMan"]
pb = rig.pose.bones
jaw = rig.matrix_world @ pb["jaw"].tail
import numpy as np
li = [i for i, m in enumerate(body.data.materials) if m and m.name.split(".")[-1] == "lips"]
lipv = sorted({v for p in body.data.polygons if p.material_index in li for v in p.vertices})
res = {}
for e in list(face_friend.EXPRESSIONS):
    face_friend.set_expression(rig, e, units=units)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg); me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    ev.to_mesh_clear()
    L = co[lipv]
    c = L[np.abs(L[:, 0]) < 0.004]
    z = np.sort(c[:, 2])
    res[e] = round(float(np.diff(z).max()) * 100, 2)
print("GAPS", res)
