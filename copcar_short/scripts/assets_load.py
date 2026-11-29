"""Import a USDZ asset, scale it to a real-world size and put it on the ground at the origin."""
import bpy
import numpy as np
from mathutils import Vector, Matrix


def bbox(objs):
    pts = []
    for o in objs:
        if o.type == 'MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    P = np.array(pts)
    return P.min(0), P.max(0)


def load_usdz(path, name, length=None, height=None, axis=1):
    """returns (root empty, mesh objects). length = size along `axis` (0=x,1=y) in metres, or height."""
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    mn, mx = bbox(new)
    s = (length / (mx[axis] - mn[axis])) if length else (height / (mx[2] - mn[2]))
    c = (mn + mx) / 2
    root.matrix_world = Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-c[0], -c[1], -mn[2])))
    bpy.context.view_layer.update()
    return root, [o for o in new if o.type == 'MESH']
