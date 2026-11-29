"""Hand-contact + face-expression scans (UPDATES 2026-11-29 #6, OWNER FIXES #2 C).
Contact: on every frame a hand holds something, the closest hand-skin vertex to the held object must be 0-3 mm.
Faces: the ARKit shape keys must actually show the planned expression at each beat.
    ~/bvenv/bin/python qa_contact.py -- <scene.blend>  -> /tmp/claude-0/qa_contact.json"""
import bpy, sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene
I = bpy.data.objects["Idiot.rig"]; O = bpy.data.objects["Officer.rig"]


def F(t):
    return int(round(t * 30)) + 1


def bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); V, P, off = [], [], 0
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        c = np.empty(n * 3); me.vertices.foreach_get("co", c)
        c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
        V += list(map(tuple, c)); P += [tuple(i + off for i in p.vertices) for p in me.polygons]; off += n; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False)


def hand_pts(rig, side):
    """skin vertices weighted to the hand / finger bones"""
    body = [o for o in bpy.data.objects if o.parent == rig and o.name == rig.name[:-4]][0]
    groups = {g.index for g in body.vertex_groups if g.name.startswith(side + "Hand") or g.name.startswith("metacarpal") and g.name.endswith(side[0])}
    idx = [v.index for v in body.data.vertices if any(gr.group in groups and gr.weight > 0.5 for gr in v.groups)]
    dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); me = e.to_mesh()
    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
    c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
    e.to_mesh_clear()
    idx = [i for i in idx if i < len(c)]
    return c[idx]


def objs_named(prefixes):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(prefixes)]


sedan = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and o.parent.name.startswith("SedanB")]
door = objs_named(("Door_shell",))
idiot_skin = [o for o in bpy.data.objects if o.parent == I and (o.name == "Idiot" or "suit" in o.name)]
HOLDS = [("idiot R hand on the sedan handle", I, "Right", sedan, 0.1, 0.9),
         ("idiot R hand on the grey car handle", I, "Right", door, 4.9, 5.25),
         ("idiot R hand on the open door top", I, "Right", door, 5.85, 9.05),
         ("officer L hand gripping the wrists", O, "Left", idiot_skin, 11.35, 16.5),
         ("officer R hand on the cuffs / upper arm", O, "Right", idiot_skin + objs_named(("Cuff",)), 11.5, 16.5)]
R = {"contact": {}, "faces": {}}
for name, rig, side, objs, t0, t1 in HOLDS:
    gaps = []
    for f in range(F(t0), F(t1) + 1):
        sc.frame_set(f)
        tree = bvh(objs); hp = hand_pts(rig, side)
        gaps.append(min(tree.find_nearest(Vector(p))[3] for p in hp[::2]) * 1000)
    g = np.array(gaps)
    R["contact"][name] = dict(frames=len(g), max_gap_mm=round(float(g.max()), 1), fails=int((g > 3.0).sum()))
# faces: the planned expression must be on the face at each beat
EXP = [("idiot disappointed", I, 1.4, ["mouthFrownLeft", "browInnerUp"]), ("idiot grin", I, 3.7, ["mouthSmileLeft"]),
       ("idiot shock", I, 6.5, ["eyeWideLeft", "jawOpen"]), ("idiot defeated", I, 12.0, ["mouthFrownLeft"]),
       ("officer warm smile", O, 6.8, ["mouthSmileLeft", "cheekSquintLeft"])]
for name, rig, t, keys in EXP:
    sc.frame_set(F(t))
    body = [o for o in bpy.data.objects if o.parent == rig and o.name == rig.name[:-4]][0]
    vals = {k: round(body.data.shape_keys.key_blocks[k].value, 2) for k in keys}
    R["faces"][name] = dict(t=t, values=vals, ok=all(v >= 0.2 for v in vals.values()))
json.dump(R, open("/tmp/claude-0/qa_contact.json", "w"), indent=1)
print("CONTACT", json.dumps(R))
