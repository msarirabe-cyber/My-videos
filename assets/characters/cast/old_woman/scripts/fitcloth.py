"""Garment layering fixes in the REST pose (run once at build time):
tuck(inner, outer): every vertex of the inner garment (skirt / slacks waistband) that lies under the outer garment
(sweater / blouse) is pulled toward the body axis so it stays >= GAP inside the outer garment's surface, never closer
than SKIN to the skin. Vertices just below the outer hem are blended so there is no step."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

GAP = 0.005
SKIN = 0.002


def rest_world(o):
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
    mw = np.array(o.matrix_world)
    return co @ mw[:3, :3].T + mw[:3, 3]


def bvh_of(o, W=None):
    W = rest_world(o) if W is None else W
    polys = [tuple(p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons([tuple(v) for v in W], polys, all_triangles=False)


def set_rest_world(o, W):
    mw = np.array(o.matrix_world)
    inv = np.linalg.inv(mw)
    loc = W @ inv[:3, :3].T + inv[:3, 3]
    me = o.data
    flat = loc.ravel()
    if me.shape_keys:
        # put the change on every key so the mixed result moves by the same delta
        old = rest_world(o)
        d = (W - old) @ inv[:3, :3].T
        for kb in me.shape_keys.key_blocks:
            k = np.empty(len(me.vertices) * 3); kb.data.foreach_get("co", k)
            kb.data.foreach_set("co", (k.reshape(-1, 3) + d).ravel())
        base = np.empty(len(me.vertices) * 3); me.shape_keys.key_blocks[0].data.foreach_get("co", base)
        me.vertices.foreach_set("co", base)
    else:
        me.vertices.foreach_set("co", flat)
    me.update()


def tuck(inner, outer, body, rig, below=0.03):
    """returns number of moved vertices"""
    Wi = rest_world(inner)
    Wo = rest_world(outer)
    to = bvh_of(outer, Wo)
    tb = bvh_of(body)
    hips = rig.matrix_world @ rig.data.bones["Hips"].head_local
    sp2 = rig.matrix_world @ rig.data.bones["Spine2"].head_local
    hem = Wo[:, 2].min()
    moved = 0
    new = Wi.copy()
    for i, p in enumerate(Wi):
        if p[2] < hem - below or p[2] > sp2.z:
            continue
        # body axis at this height (straight line hips -> Spine2), ray outward through the vertex
        t = (p[2] - hips.z) / max(1e-6, sp2.z - hips.z)
        ax = Vector(hips) + (Vector(sp2) - Vector(hips)) * max(0.0, min(1.0, t))
        ax.z = p[2]
        d = Vector(p) - ax
        r = d.length
        if r < 1e-4:
            continue
        dn = d / r
        h = to.ray_cast(ax, dn, 1.0)
        if h[0] is None:
            continue
        ro = (h[0] - ax).length
        hs = tb.ray_cast(ax + dn * 0.0, dn, 1.0)
        rs = (hs[0] - ax).length if hs[0] is not None else 0.0
        want = max(rs + SKIN, ro - GAP)
        if p[2] < hem:                       # below the hem: fade the pull out over `below`
            w = 1.0 - (hem - p[2]) / below
            want = r + (want - r) * w
        if r > want:
            new[i] = np.array(ax + dn * want)
            moved += 1
    set_rest_world(inner, new)
    return moved


def covered_body_verts(body, garment, maxd=0.04, collar_z=None, edge=(0.035, 0.012)):
    """body vertices (rest pose) whose outward normal ray meets the garment within maxd: those are under the cloth
    and are hidden by the outfit mask, so skin can never poke through a tight garment while moving"""
    import bmesh
    Wb = rest_world(body)
    bm = bmesh.new(); bm.from_mesh(body.data)
    for v, p in zip(bm.verts, Wb):
        v.co = Vector(p)
    bm.normal_update()
    Wg = rest_world(garment)
    tg = bvh_of(garment, Wg)
    # garment openings (collar, cuffs, hems): keep the skin there visible, or a dark gap shows inside the opening
    from mathutils.kdtree import KDTree
    gb = bmesh.new(); gb.from_mesh(garment.data)
    edge_v = {v.index for e in gb.edges if e.is_boundary for v in e.verts}
    gb.free()
    kd = KDTree(max(1, len(edge_v)))
    for i in edge_v:
        kd.insert(Vector(Wg[i]), i)
    kd.balance()
    out = []
    for v in bm.verts:
        n = v.normal
        if n.length < 0.5:
            continue
        # only the COLLAR opening (above collar_z) keeps its skin; hems / cuffs must stay fully covered
        # openings: the collar keeps 3.5 cm of skin, cuffs / hems 1.2 cm (no jagged mask edge, no gap when cloth rides up)
        if edge_v and kd.find(v.co)[2] < (edge[0] if (collar_z is None or v.co.z > collar_z) else edge[1]):
            continue
        h = tg.ray_cast(v.co + n * 0.0005, n, maxd)
        if h[0] is None:
            # skin already OUTSIDE a tight garment in the rest pose: the cloth is just behind the skin
            h = tg.ray_cast(v.co, -n, 0.025)
        if h[0] is not None:
            out.append(v.index)
    bm.free()
    return out


def drape_over(outer, inner, rig, gap=0.02, soft=8):
    """the OUTER garment (long cardigan) is pushed outward so it hangs over a fuller INNER garment (long full skirt)
    instead of the skirt poking through it: each outer vertex below Spine2 moves out along the ray from the body axis
    until it is >= gap outside the inner surface; the push is spread to neighbours so the cloth stays smooth."""
    Wo = rest_world(outer)
    ti = bvh_of(inner)
    hips = rig.matrix_world @ rig.data.bones["Hips"].head_local
    sp2 = rig.matrix_world @ rig.data.bones["Spine2"].head_local
    n = len(Wo)
    push = np.zeros(n)
    dirs = np.zeros((n, 3))
    for i, p in enumerate(Wo):
        if p[2] > sp2.z:
            continue
        t = (p[2] - hips.z) / max(1e-6, sp2.z - hips.z)
        ax = Vector(hips) + (Vector(sp2) - Vector(hips)) * max(0.0, min(1.0, t))
        ax.z = p[2]
        d = Vector(p) - ax
        r = d.length
        if r < 1e-4:
            continue
        dn = d / r
        dirs[i] = dn
        ri = 0.0
        from mathutils import Matrix as _M
        for ang in (-0.16, -0.08, 0.0, 0.08, 0.16):              # the outermost skirt surface (pleats) around this direction
            dd = _M.Rotation(ang, 3, 'Z') @ dn
            o = Vector(ax)
            for _k in range(8):
                h = ti.ray_cast(o, dd, 1.0)
                if h[0] is None:
                    break
                ri = max(ri, (h[0] - ax).length)
                o = h[0] + dd * 1e-4
        if ri and ri + gap > r:
            push[i] = ri + gap - r
    # soft falloff to the neighbours (no dents / steps in the cloth)
    nb = [[] for _ in range(n)]
    for e in outer.data.edges:
        a, b = e.vertices
        nb[a].append(b); nb[b].append(a)
    for _ in range(soft):
        avg = np.array([push[l].mean() if l else 0.0 for l in nb])
        push = np.maximum(push, 0.85 * avg)
    new = Wo + dirs * push[:, None]
    set_rest_world(outer, new)
    return int((push > 1e-4).sum())
