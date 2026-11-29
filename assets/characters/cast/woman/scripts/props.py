"""Small test props built in code (CLAUDE.md 2: small props may be built - real sizes, bevelled, real materials):
cup    - paper/ceramic coffee cup, 8 cm wide at the top, 6.5 cm at the base, 9.5 cm tall, rolled rim
handle - round bag/cart handle bar, 3 cm thick, 14 cm wide, with end caps
chair  - simple wooden chair (seat 45 cm high) for the sit test"""
import math, bpy, bmesh
from mathutils import Vector, Matrix


def _mat(name, rgb, rough=0.4, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def _obj(name, bm, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def _lathe(prof, seg=48):
    """profile [(r, z)] -> closed-ish surface of revolution about Z"""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z))
                      for i in range(seg)])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0][::-1])
    return bm


def _place(o, center, axis):
    """object Z axis along `axis`, origin at its middle"""
    q = Vector(axis).normalized().to_track_quat('Z', 'Y')
    o.matrix_world = Matrix.Translation(center) @ q.to_matrix().to_4x4()
    bpy.context.view_layer.update()


def cup(center, axis_hint, axis=(0, 0, 1)):
    """coffee cup, axis = `axis` (world Z = standing upright), centred at `center`"""
    H = 0.095
    prof = [(0.0001, -H / 2), (0.031, -H / 2), (0.0325, -H / 2 + 0.003), (0.0405, H / 2 - 0.004),
            (0.0415, H / 2 - 0.001), (0.0405, H / 2), (0.0385, H / 2 - 0.002), (0.0372, H / 2 - 0.012),
            (0.0001, H / 2 - 0.012)]
    o = _obj("Cup", _lathe(prof), _mat("cup_paper", (0.85, 0.82, 0.76), 0.55))
    ax = Vector(axis)
    if ax.z < 0:
        ax = -ax                     # opening up
    _place(o, center, ax)
    return o


def handle(center, axis):
    """round handle bar along `axis` (the hand's knuckle line)"""
    L, R = 0.14, 0.015
    prof = [(0.0001, -L / 2), (R * 0.8, -L / 2), (R, -L / 2 + 0.004), (R, L / 2 - 0.004), (R * 0.8, L / 2),
            (0.0001, L / 2)]
    o = _obj("Handle", _lathe(prof, 32), _mat("handle_rubber", (0.04, 0.04, 0.045), 0.6))
    _place(o, center, axis)
    return o
