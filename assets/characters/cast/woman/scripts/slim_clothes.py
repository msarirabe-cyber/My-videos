"""Fit the two men's MakeHuman garments to her female body (reviewer: the work shirt and the jacket looked boxy and
broad-shouldered). In the REST pose every clothing vertex further than `ease` from her skin is pulled toward the
skin, keeping only `keep` of the extra looseness - a fitted blouse / slimmer jacket that still never touches the skin
closer than `ease`. The armature then deforms the garment as before.
    import slim_clothes; slim_clothes.slim(body, cloth, ease=0.009, keep=0.3)"""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def rest_coords(o):
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    if me.shape_keys:
        kbs = me.shape_keys.key_blocks
        base = np.empty(n * 3); kbs[0].data.foreach_get("co", base); base = base.reshape(n, 3)
        co = base.copy()
        for kb in kbs[1:]:
            if kb.value and not kb.mute:
                k = np.empty(n * 3); kb.data.foreach_get("co", k)
                co += kb.value * (k.reshape(n, 3) - base)
    return co


def slim(body, cloth, ease=0.009, keep=0.3, zmin=None, zmax=None):
    bw = np.array(body.matrix_world); cw = np.array(cloth.matrix_world)
    B = rest_coords(body) @ bw[:3, :3].T + bw[:3, 3]
    tree = BVHTree.FromPolygons([tuple(v) for v in B], [tuple(p.vertices) for p in body.data.polygons])
    C = rest_coords(cloth) @ cw[:3, :3].T + cw[:3, 3]
    new = C.copy()
    moved = 0
    for i, p in enumerate(C):
        if zmin is not None and p[2] < zmin or zmax is not None and p[2] > zmax:
            continue
        loc, nrm, idx, d = tree.find_nearest(Vector(p))
        if loc is None or d <= ease:
            continue
        v = Vector(p) - loc
        if v.dot(nrm) < 0:          # already inside? leave it (should not happen)
            continue
        dn = ease + (d - ease) * keep
        new[i] = np.array(loc + v.normalized() * dn)
        moved += 1
    inv = np.linalg.inv(cw)
    loc_new = (new @ inv[:3, :3].T + inv[:3, 3]).ravel()
    me = cloth.data
    me.vertices.foreach_set("co", loc_new)
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            kb.data.foreach_set("co", loc_new)
    me.update()
    return moved
