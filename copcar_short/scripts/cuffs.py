"""Handcuffs built in code (small prop): two steel rings sized to the character's real wrists (skin + sleeve,
measured on the evaluated mesh, 2-3 mm clearance), each with its ratchet housing, joined by a short chain
(2 links + swivels). Each ring is parented to its forearm bone so it moves with the wrist.
    cuffs.build(rig, frame)"""
import math, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix


def steel():
    m = bpy.data.materials.get("cuff_steel")
    if m:
        return m
    m = bpy.data.materials.new("cuff_steel"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (0.62, 0.63, 0.65, 1); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.22
    return m


def _link(o):
    bpy.context.scene.collection.objects.link(o); return o


def _torus(name, R, r, segs=40, rsegs=10, flat=1.0):
    """ring in the XY plane (axis Z), cross-section r (radial) x r*flat (along the axis)"""
    bm = bmesh.new()
    rows = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c, s = math.cos(a), math.sin(a)
        row = []
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            rr = R + r * math.cos(b)
            row.append(bm.verts.new((rr * c, rr * s, r * flat * math.sin(b))))
        rows.append(row)
    for i in range(segs):
        for j in range(rsegs):
            bm.faces.new((rows[i][j], rows[(i + 1) % segs][j], rows[(i + 1) % segs][(j + 1) % rsegs], rows[i][(j + 1) % rsegs]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(steel())
    return _link(bpy.data.objects.new(name, me))


def _box(name, sx, sy, sz, bevel=0.002):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(steel())
    return _link(bpy.data.objects.new(name, me))


def _mesh_points(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3) @ np.array(ev.matrix_world)[:3, :3].T + np.array(ev.matrix_world)[:3, 3]
    ev.to_mesh_clear()
    return a


def _wrist_section(rig, side):
    """bare-wrist ring position: just past the end of the sleeve, sized to the skin there"""
    dg = bpy.context.evaluated_depsgraph_get()
    hand = rig.pose.bones[side + "Hand"]
    fore = rig.pose.bones[side + "ForeArm"]
    w = np.array(rig.matrix_world @ hand.head)
    e = np.array(rig.matrix_world @ fore.head)
    ax = (w - e) / np.linalg.norm(w - e)
    other = np.array(rig.matrix_world @ rig.pose.bones[("Right" if side == "Left" else "Left") + "Hand"].head)
    body = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH' and o.name == rig.name[:-4]][0]
    clothes = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH' and "suit" in o.name]

    def local(P):
        d = P - w
        along = d @ ax
        radial = np.linalg.norm(d - np.outer(along, ax), axis=1)
        mine = np.linalg.norm(P - w, axis=1) < np.linalg.norm(P - other, axis=1)
        return along, radial, mine
    S = np.concatenate([_mesh_points(o, dg) for o in clothes]) if clothes else np.zeros((0, 3))
    sa, sr, sm = local(S)
    sleeve = sm & (sr < 0.07) & (sa > -0.15) & (sa < 0.08)
    end = sa[sleeve].max() if sleeve.any() else -0.03          # sleeve end along the forearm (0 = wrist joint)
    # ring 1.5 cm inside the (snug) sleeve end, sized to sleeve + skin there
    t = min(end - 0.015, -0.008)          # just above the wrist joint (the hem covers the wider hand base)
    B = np.concatenate([_mesh_points(body, dg), S])
    ba, br, bm = local(B)
    sel = bm & (np.abs(ba - t) < 0.009) & (br < 0.05)      # sleeve + skin only (the jacket hem can be near)
    c = w + ax * t
    return Vector(c), Vector(ax), float(br[sel].max()), float(end)


def build(rig, frame=None, clearance=0.003):
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    parts = {}
    rings = {}
    for side in ("Left", "Right"):
        c, ax, rad, end = _wrist_section(rig, side)
        print('CUFF', side, 'sleeve end', round(end, 3), 'wrist radius', round(rad, 4))
        R = rad + clearance + 0.003           # ring centre-line radius (bar 3 mm thick)
        ring = _torus(f"Cuff_{side}", R, 0.003, flat=2.2)
        # orient: ring axis (local Z) along the forearm
        q = ax.to_track_quat('Z', 'Y')
        ring.matrix_world = Matrix.Translation(c) @ q.to_matrix().to_4x4()
        rings[side] = (ring, c, ax, R)
        parts[side] = [ring]
    # housings on the facing sides + chain between them
    cL, cR = rings["Left"][1], rings["Right"][1]
    mid = (cL + cR) / 2
    for side in ("Left", "Right"):
        ring, c, ax, R = rings[side]
        other = (cR if side == "Left" else cL)
        to = (other - c); to = (to - to.project(ax)).normalized()
        hp = c + to * (R + 0.006)
        hz = _box(f"CuffHousing_{side}", 0.012, 0.03, 0.009)
        y = ax.cross(to).normalized()
        hz.matrix_world = Matrix.Translation(hp) @ Matrix((to, y, ax)).transposed().to_4x4()
        parts[side].append(hz)
        rings[side] = (ring, c, ax, R, hp + to * 0.008)
    a, b = rings["Left"][4], rings["Right"][4]
    n = 3
    for i in range(n):
        p = a.lerp(b, (i + 0.5) / n)
        lk = _torus(f"CuffLink_{i}", 0.0075, 0.0018, segs=20, rsegs=6)
        d = (b - a).normalized()
        up = Vector((0, 0, 1)) if i % 2 == 0 else d.cross(Vector((0, 0, 1))).normalized()
        lk.matrix_world = Matrix.Translation(p) @ (d.to_track_quat('Y', 'Z').to_matrix().to_4x4()) @ Matrix.Rotation(math.radians(90 * (i % 2)), 4, 'Y') @ Matrix.Scale(1.0, 4) @ Matrix.Diagonal((1.0, 1.7, 1.0, 1.0))
    # parent rings/housings to their forearm bones (chain to the left one)
    for side in ("Left", "Right"):
        for o in parts[side]:
            mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = side + "ForeArm"
            bpy.context.view_layer.update(); o.matrix_world = mw
    for o in [x for x in bpy.data.objects if x.name.startswith("CuffLink_")]:
        mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = "LeftForeArm"
        bpy.context.view_layer.update(); o.matrix_world = mw
    return parts
