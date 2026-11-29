"""Every-frame penetration scan on the saved scene (UPDATES 2026-11-27): BVH triangle OVERLAP (not closest-point
'inside' tests, which give false hits on open car-shell meshes).
    ~/bvenv/bin/python scan.py -- <scene.blend> [step] [f0] [f1]
Pairs: idiot / officer (visible render geometry, MPFB helper geometry masked) vs grey car body, door, interior,
beige sedan, each other; plus body-vs-own-clothes. Prints frames + number of intersecting triangle pairs."""
import bpy, sys, json
import numpy as np
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
step = int(a[1]) if len(a) > 1 else 2
sc = bpy.context.scene
f0 = int(a[2]) if len(a) > 2 else sc.frame_start
f1 = int(a[3]) if len(a) > 3 else sc.frame_end


def world_bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    V, P, off = [], [], 0
    for o in objs:
        if o.hide_render or (o.parent and o.parent.hide_render):
            continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        n = len(me.vertices)
        if n == 0:
            e.to_mesh_clear(); continue
        co = np.empty(n * 3); me.vertices.foreach_get("co", co)
        mw = np.array(e.matrix_world)
        co = co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3]
        V.extend(map(tuple, co)); P.extend(tuple(i + off for i in p.vertices) for p in me.polygons)
        off += n; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False) if P else None


def char_parts(rig):
    kids = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH']
    for o in kids:
        for md in o.modifiers:
            if md.type == 'MASK':
                md.show_viewport = md.show_render        # helper geometry stays hidden, like the render
            if md.type == 'SUBSURF':
                md.levels = 0
    body = [o for o in kids if o.name == rig.name[:-4]]
    rest = [o for o in kids if o not in body and "eyelash" not in o.name and "eyebrow" not in o.name
            and "high-poly" not in o.name and "teeth" not in o.name and "tongue" not in o.name]
    return body, rest


I = bpy.data.objects["Idiot.rig"]; O = bpy.data.objects["Officer.rig"]
ib, ir = char_parts(I); ob, orr = char_parts(O)
car = [o for o in bpy.data.objects if o.name.startswith("CrownVic_Body") and o.type == "MESH"]
door = [o for o in bpy.data.objects if o.name.startswith("Door_shell") or o.name.startswith("Door_glass")]
inter = [o for o in bpy.data.objects if o.name.startswith("interior") and o.type == "MESH"]
sedB = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and o.parent.name.startswith("SedanB")]
road = [o for o in bpy.data.objects if o.name in ("Road",)]
report = {}


def hit(name, f, a_, b_):
    if a_ is None or b_ is None:
        return
    n = len(a_.overlap(b_))
    if n:
        report.setdefault(name, []).append((f, n))


for f in range(f0, f1 + 1, step):
    sc.frame_set(f)
    Ii = world_bvh(ib + ir); Oo = world_bvh(ob + orr)
    C = world_bvh(car); D = world_bvh(door); N = world_bvh(inter); S = world_bvh(sedB)
    hit("idiot x car body", f, Ii, C); hit("idiot x door", f, Ii, D); hit("idiot x sedan", f, Ii, S)
    hit("officer x car body", f, Oo, C); hit("officer x door", f, Oo, D); hit("officer x interior", f, Oo, N)
    hide = O.hide_render or any(o.hide_render for o in ob)
    if not hide:
        hit("idiot x officer", f, Ii, Oo)
    hit("idiot body x own clothes", f, world_bvh(ib), world_bvh([o for o in ir if "suit" in o.name]))
    hit("officer body x own clothes", f, world_bvh(ob), world_bvh([o for o in orr if "suit" in o.name]))
    print("SCAN", f, flush=True)
for k, v in report.items():
    print(f"RESULT {k}: {len(v)} frames, worst {max(x[1] for x in v)} tri-pairs, frames {[x[0] for x in v][:25]}")
json.dump(report, open("/tmp/claude-0/scan_report.json", "w"))
print("RESULT total pairs with hits:", len(report))
