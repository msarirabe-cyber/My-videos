"""Reeser Short scripted checks (run per frame): feet on the floor, objects resting on their surfaces,
mesh intersections between characters and props, hand contact on held objects, camera not inside geometry."""
import bpy, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def world_mesh(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
    e.to_mesh_clear(); return V, F


def bvh(o, dg):
    V, F = world_mesh(o, dg)
    return BVHTree.FromPolygons(V, F) if F else None, V


def overlap(a, b, dg):
    ta, _ = bvh(a, dg); tb, _ = bvh(b, dg)
    if ta is None or tb is None: return 0
    return len(ta.overlap(tb))


def family(o):
    r = o
    while r.parent is not None: r = r.parent
    out = [r]; st = [r]
    while st:
        x = st.pop()
        for c in x.children: out.append(c); st.append(c)
    return out


def lowest_gap(o, dg, ignore=()):
    """gap between the object's lowest point and the surface right under it (negative = sunk in).
    The object (and its parent/child family) is hidden while casting, so touching faces can't confuse the ray."""
    V, _ = world_mesh(o, dg)
    if not V: return None
    lo = min(V, key=lambda p: p.z); sc = bpy.context.scene
    fam = family(o); state = [(f, f.hide_viewport) for f in fam]
    for f in fam: f.hide_viewport = True
    bpy.context.view_layer.update(); dg2 = bpy.context.evaluated_depsgraph_get()
    org = Vector((lo.x, lo.y, lo.z + 0.25)); res = None
    for _ in range(10):
        hit, loc, n, i, ob, M = sc.ray_cast(dg2, org, Vector((0, 0, -1)))
        if not hit: res = lo.z; break
        if ob.name.startswith(('Flake', 'AshFlakes')) or ob.name in ignore: org = loc - Vector((0, 0, 1e-4)); continue
        res = lo.z - loc.z; break
    for f, h in state: f.hide_viewport = h
    bpy.context.view_layer.update()
    return res


def camera_inside(cam, dg, objs):
    """inside a solid: in (nearly) every direction the first surface hit is a back face of the same object"""
    p = cam.matrix_world.translation; sc = bpy.context.scene; votes = {}
    dirs = [Vector(d).normalized() for d in ((1, 0.01, 0.02), (-1, 0.02, 0.01), (0.01, 1, 0.02), (0.02, -1, 0.01), (0.01, 0.02, 1), (0.02, 0.01, -1))]
    for d in dirs:
        hit, loc, nr, i, ob, M = sc.ray_cast(dg, p, d)
        if hit and nr.dot(d) > 0 and not ob.name.startswith(('Curtain', 'Flake', 'AshFlakes', 'Scorch', 'Glass', 'Picture', 'Newspaper', 'HallPaperW', 'Material2')):
            votes[ob.name] = votes.get(ob.name, 0) + 1
    for k, v in votes.items():
        if v >= 5: return k
    return False
