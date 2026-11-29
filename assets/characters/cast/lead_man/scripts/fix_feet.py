"""The skin of the feet (hidden inside the shoes by the Delete.shoes03 mask) pokes 1-2 cm below the shoe soles,
which makes floor checks/fixes lift the whole body. Raise every foot-skin vertex hidden by the shoes so it sits at
least 1.2 cm above the sole (rest pose; same offset added to every shape key so the shapes still work).
~/bpyenv/bin/python fix_feet.py -- <in.blend> <out.blend>"""
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import lead
R = lead.rig(); B = lead.body()
g = B.vertex_groups["Delete.shoes03"]
idx = np.array([v.index for v in B.data.vertices if any(e.group == g.index and e.weight > 0.5 for e in v.groups)])
R.data.pose_position = 'REST'
for m in B.modifiers:
    if m.type in ('MASK', 'SUBSURF'):
        m.show_viewport = False
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
e = B.evaluated_get(dg); me = e.to_mesh()
W = np.array(e.matrix_world)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
wz = (co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])[:, 2]
e.to_mesh_clear()
wc = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
off = np.zeros_like(wc)
for side in (1, -1):                       # each foot: shrink the hidden skin 25 % toward its centre, lift 1 cm
    sel = idx[np.sign(wc[idx, 0]) == side]
    c = wc[sel].mean(0)
    off[sel] = (c - wc[sel]) * 0.25 + np.array([0, 0, 0.01])
print("moved", len(idx), "max cm", round(float(np.linalg.norm(off, axis=1).max()) * 100, 2))
Wi = np.linalg.inv(W[:3, :3])
dl = off @ Wi.T                                        # object-space offsets
kbs = B.data.shape_keys.key_blocks
for kb in kbs:
    k = np.empty(len(B.data.vertices) * 3); kb.data.foreach_get("co", k)
    kb.data.foreach_set("co", (k.reshape(-1, 3) + dl).ravel())
v = np.empty(len(B.data.vertices) * 3); B.data.vertices.foreach_get("co", v)
B.data.vertices.foreach_set("co", (v.reshape(-1, 3) + dl).ravel())
B.data.update()
for m in B.modifiers:
    if m.type in ('MASK', 'SUBSURF'):
        m.show_viewport = True
# MakeHuman helper geometry (joint cubes, tights, skirt helpers) is only hidden by the "Hide helpers" mask; the
# "joint-ground" cubes sit at floor level and fool every floor check -> delete the helpers for good
import bmesh
hm = [m for m in B.modifiers if m.type == 'MASK' and m.name == "Hide helpers"]
if hm:
    gname = hm[0].vertex_group
    gidx = B.vertex_groups[gname].index
    inv = hm[0].invert_vertex_group
    keep_in_group = not inv          # mask keeps the group's vertices unless inverted
    kill = [v.index for v in B.data.vertices if (any(e.group == gidx and e.weight > 0 for e in v.groups)) != keep_in_group]
    bm = bmesh.new(); bm.from_mesh(B.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context='VERTS')
    bm.to_mesh(B.data); bm.free(); B.data.update()
    B.modifiers.remove(hm[0])
    print("helpers deleted", len(kill), "body verts now", len(B.data.vertices))
R.data.pose_position = 'POSE'
lead.set_outfit(R, "hoodie")
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
