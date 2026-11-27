"""shared penetration tests (generalized winding number) used by anim.py fixes and scan.py"""
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def tris(pl):
    out = []
    for p in pl:
        for k in range(1, len(p) - 1): out.append((p[0], p[k], p[k + 1]))
    return np.array(out, dtype=np.int64)


def winding(P, V, T, chunk=48):
    A0, B0, C0 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    out = np.zeros(len(P))
    for s in range(0, len(P), chunk):
        p = P[s:s + chunk, None, :]
        a = A0[None] - p; b = B0[None] - p; c = C0[None] - p
        la, lb, lc = (np.linalg.norm(x, axis=-1) for x in (a, b, c))
        det = np.einsum('ijk,ijk->ij', a, np.cross(b, c))
        den = la * lb * lc + np.einsum('ijk,ijk->ij', a, b) * lc + np.einsum('ijk,ijk->ij', b, c) * la + np.einsum('ijk,ijk->ij', c, a) * lb
        out[s:s + chunk] = 2 * np.arctan2(det, den).sum(1) / (4 * np.pi)
    return out


def eval_obj(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    mw = np.array(e.matrix_world); co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    pl = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
    return co, pl


def depth_inside(P, co, pl, other_mask_poly, thr=1.0, cap=0.03):
    """max penetration (m) of points P inside the body (winding > thr), measured to the nearest
    surface of the polygons allowed by other_mask_poly (list of bools)"""
    w = winding(P, co, tris(pl))
    idx = np.nonzero(w > thr)[0]
    if not len(idx): return 0.0
    other = [pp for i, pp in enumerate(pl) if other_mask_poly[i]]
    tr = BVHTree.FromPolygons([tuple(v) for v in co], other)
    d = 0.0
    for k in idx:
        loc, nrm, _, dist = tr.find_nearest(Vector(P[k]))
        if dist < cap: d = max(d, dist)
    return d
