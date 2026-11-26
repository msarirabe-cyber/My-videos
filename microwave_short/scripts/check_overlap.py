"""scripted check: do any of the built props go into the apartment (walls, counter, table)?"""
import bpy, bmesh
from mathutils.bvhtree import BVHTree

PROP_PREFIX = ('MW_', 'Phone', 'Burnt', 'Mon_', 'KB_', 'Mouse', 'DeskChair')


def tree(o, dg, shrink=0.0):
    """BVH in WORLD space (FromObject alone is in the object's local space). shrink: move each
    vertex inward along its normal, so plain resting contact is not reported as overlap"""
    e = o.evaluated_get(dg); me = e.to_mesh()
    mw = e.matrix_world
    n3 = mw.to_3x3().inverted().transposed()
    verts = [mw @ v.co - (n3 @ v.normal).normalized() * shrink for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def report():
    dg = bpy.context.evaluated_depsgraph_get()
    apt = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Material') and o.visible_get()]
    props = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(PROP_PREFIX) and o.visible_get() and not o.hide_render]
    at = [(o, tree(o, dg)) for o in apt]
    bad = []
    for p in props:
        tp = tree(p, dg, shrink=0.002)
        for o, ta in at:
            if tp.overlap(ta):
                bad.append((p.name, o.name))
    print('OVERLAP', bad if bad else 'none')
    return bad


def gaps(names=('Microwave', 'Burnt', 'Keyboard', 'Mouse', 'Monitor')):
    """gap (cm) between each prop's lowest point and the apartment surface under it"""
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for n in names:
        r = bpy.data.objects.get(n)
        if r is None:
            continue
        parts = [r] + list(r.children_recursive)
        pts = []
        for o in parts:
            if o.type == 'MESH' and not o.hide_render:
                e = o.evaluated_get(dg); me = e.to_mesh()
                pts += [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
        low = min(p.z for p in pts)
        lowest = None
        for o in parts:
            if o.type == 'MESH' and not o.hide_render:
                e = o.evaluated_get(dg); me = e.to_mesh()
                if any((e.matrix_world @ v.co).z <= low + 1e-6 for v in me.vertices):
                    lowest = o.name
                e.to_mesh_clear()
        c = sum(pts, Vector()) / len(pts)
        hide = [o for o in parts if o.type == 'MESH']
        for o in hide: o.hide_set(True)
        dg2 = bpy.context.evaluated_depsgraph_get()
        h, loc, nn, i, ob, m = bpy.context.scene.ray_cast(dg2, Vector((c.x, c.y, low + 0.05)), Vector((0, 0, -1)))
        for o in hide: o.hide_set(False)
        out[n] = (round((low - loc.z) * 100, 2) if h else None, lowest, ob.name if h else None)
    print('GAPS_CM', out)
    return out
