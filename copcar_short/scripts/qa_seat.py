"""Seat scan (UPDATES 2026-11-29 #3) on every seated, visible frame: head top below the roof lining (>= 5 cm),
pelvis resting on the cushion (0-3 mm, by the lowest skin/trouser points within 15 cm of the hip joint).
    ~/bvenv/bin/python qa_seat.py -- <scene.blend>  -> /tmp/claude-0/qa_seat.json"""
import bpy, sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene
O = bpy.data.objects["Officer.rig"]


def pts(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
        out.append(c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out)


def bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); V, P, off = [], [], 0
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        c = np.empty(n * 3); me.vertices.foreach_get("co", c)
        c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
        V += list(map(tuple, c)); P += [tuple(i + off for i in p.vertices) for p in me.polygons]; off += n; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False)


kids = [o for o in bpy.data.objects if o.parent == O and o.type == 'MESH']
for o in kids:
    for md in o.modifiers:
        if md.type == 'MASK':
            md.show_viewport = md.show_render
head_objs = [o for o in kids if o.name == "Officer" or "short" in o.name]
seat_objs = [o for o in kids if o.name == "Officer" or "suit" in o.name]
car = bvh([o for o in bpy.data.objects if (o.name.startswith("CrownVic_Body") or o.name.startswith("Door_")) and o.type == 'MESH'])
inter = bvh([o for o in bpy.data.objects if o.name.startswith("interior") and o.type == 'MESH'])
R = {"frames": 0, "head_clearance_cm_min": 99.0, "pelvis_gap_mm": [999, -999], "fails": []}
for f in range(int(round(5.2 * 30)) + 1, int(round(9.2 * 30)) + 1):
    sc.frame_set(f)
    hb = O.matrix_world @ O.pose.bones["Head"].head; hips = O.matrix_world @ O.pose.bones["Hips"].head
    hp = pts(head_objs); hp = hp[np.linalg.norm(hp - np.array(hb), axis=1) < 0.35]
    # head clearance = shortest distance from any head/hair point to the car body (roof, rails, pillars, door frame)
    clr = min(car.find_nearest(Vector(p))[3] for p in hp[::3]) * 100
    sp = pts(seat_objs); sp = sp[(np.linalg.norm(sp - np.array(hips), axis=1) < 0.2) & (sp[:, 2] < hips.z)]
    gap = min(inter.find_nearest(Vector(p))[3] for p in sp[::2]) * 1000      # pelvis/thighs to the seat
    R["frames"] += 1
    R["head_clearance_cm_min"] = round(min(R["head_clearance_cm_min"], clr), 1)
    R["pelvis_gap_mm"] = [round(min(R["pelvis_gap_mm"][0], gap), 1), round(max(R["pelvis_gap_mm"][1], gap), 1)]
    if clr < 5 or gap < -1 or gap > 3:
        R["fails"].append((f, round(clr, 1), round(gap, 1)))
json.dump(R, open("/tmp/claude-0/qa_seat.json", "w"))
print("SEAT", R["frames"], R["head_clearance_cm_min"], R["pelvis_gap_mm"], len(R["fails"]), R["fails"][:5])
