"""small real-size props for the hand tests (built in code: proper curved shapes, bevels, real materials)"""
import math, bpy, bmesh
from mathutils import Vector, Matrix
from look_cast import plastic, metal


def _obj(name, bm, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def cup(name="cup", r=0.041, h=0.10, wall=0.004):
    """ceramic coffee mug body (no handle - held around the body), rounded rim, open top"""
    bm = bmesh.new()
    prof = [(r * 0.92, 0.0), (r, 0.006), (r, h - 0.004), (r - 0.0015, h), (r - wall, h - 0.002), (r - wall, 0.008),
            (0.0, 0.008)]
    n = 48
    rings = []
    for (rr, z) in prof:
        rings.append([bm.verts.new((rr * math.cos(2 * math.pi * i / n), rr * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(rings[0])))
    m = plastic("mug_ceramic", (0.82, 0.80, 0.76), 0.25)
    o = _obj(name, bm, m)
    md = o.modifiers.new("sub", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    return o


def bar(name="handle", r=0.012, length=0.16):
    """brushed-steel grab handle (rounded ends)"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=r, radius2=r, depth=length)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(abs(e.verts[0].co.z) - length / 2) < 1e-4 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6],
                    offset=r * 0.4, segments=4, affect='EDGES')
    return _obj(name, bm, metal("brushed_steel", (0.7, 0.7, 0.72), 0.35))


def place_axis(o, centre, axis, along_z_center=True, h=None):
    """put object o (built along +Z) with its axis along `axis`, centred at `centre`"""
    q = Vector((0, 0, 1)).rotation_difference(axis.normalized())
    M = Matrix.Translation(centre) @ q.to_matrix().to_4x4()
    if h is not None:
        M = M @ Matrix.Translation((0, 0, -h / 2))
    o.matrix_world = M
    bpy.context.view_layer.update()
