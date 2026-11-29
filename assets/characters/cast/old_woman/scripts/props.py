"""Small built props for the hand stills (CLAUDE.md 2: curved, bevelled, real size, real materials).
mug(): ceramic mug 8 cm across, 9.5 cm tall, rounded rim, D-handle.  cane(): wooden crook walking cane, 2.6 cm thick."""
import math, bpy, bmesh
from mathutils import Vector, Matrix


def _mat(name, rgb, rough, coat=0.0, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Metallic'].default_value = metallic
    return m


def _wood(name="cane_wood"):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new('ShaderNodeTexCoord'); wave = nt.nodes.new('ShaderNodeTexWave')
    wave.inputs['Scale'].default_value = 6.0; wave.inputs['Distortion'].default_value = 6.0
    wave.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.10, 0.045, 0.02, 1); ramp.color_ramp.elements[1].color = (0.24, 0.12, 0.05, 1)
    nt.links.new(wave.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.35; b.inputs['Coat Weight'].default_value = 0.4
    return m


def to_mesh(o):
    """curve -> mesh with outward normals (the auto-grip uses signed distances)"""
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.view_layer.objects.active
    import bmesh as _b
    bm = _b.new(); bm.from_mesh(o.data)
    _b.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def mug(name="Mug", r=0.04, h=0.095, wall=0.004):
    # lathe profile (outer up, rim round, inner down, floor)
    prof = [(0.0, 0.0), (r - 0.006, 0.0), (r - 0.002, 0.002), (r, 0.008), (r, h - 0.003), (r - wall / 2, h), (r - wall, h - 0.003),
            (r - wall, 0.008), (r - wall - 0.004, wall + 0.002), (0.0, wall + 0.002)]
    bm = bmesh.new()
    n = 48
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rings.append([bm.verts.new((x * math.cos(a), x * math.sin(a), z)) for x, z in prof])
    for i in range(n):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(len(prof) - 1):
            try:
                bm.faces.new((A[k], B[k], B[k + 1], A[k + 1]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.modifiers.new("sub", 'SUBSURF').levels = 1
    me.materials.append(_mat("mug_ceramic", (0.78, 0.74, 0.66), 0.15, coat=0.6))
    # D handle: bevelled curve on the +X side
    cu = bpy.data.curves.new(name + "_h", 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    for bp, p in zip(sp.bezier_points, ((r - 0.002, 0, h * 0.80), (r + 0.032, 0, h * 0.5), (r - 0.002, 0, h * 0.22))):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = 0.0055; cu.bevel_resolution = 4; cu.use_fill_caps = True
    ho = bpy.data.objects.new(name + "_handle", cu); bpy.context.scene.collection.objects.link(ho)
    ho.data.materials.append(me.materials[0])
    ho.parent = o
    to_mesh(ho)
    return o, ho


def cane(name="Cane", r=0.013, length=0.86):
    """grip segment along local X (centre at the origin), shaft hangs from the +X end along -Z, crook hook at -X"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER')
    pts = [(0.055, 0, -length), (0.055, 0, -0.06), (0.05, 0, 0.0), (-0.03, 0, 0.0), (-0.085, 0, -0.03), (-0.075, 0, -0.085)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = r; cu.bevel_resolution = 6; cu.use_fill_caps = True; cu.resolution_u = 16
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(_wood())
    o = to_mesh(o)
    # rubber tip
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 1.15, depth=0.035, location=(0.055, 0, -length + 0.0))
    tip = bpy.context.object; tip.name = name + "_tip"
    bev = tip.modifiers.new("b", 'BEVEL'); bev.width = 0.004; bev.segments = 3
    tip.data.materials.append(_mat("rubber", (0.02, 0.02, 0.02), 0.7))
    tip.parent = o
    return o


def grab_bar(name="GrabBar", r=0.016, length=0.36):
    """brushed-steel grab bar (bus / bathroom rail), axis along local Z, rounded ends"""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=length, vertices=32, location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    bev = o.modifiers.new("b", 'BEVEL'); bev.width = 0.004; bev.segments = 4
    bpy.ops.object.modifier_apply(modifier="b")
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(_mat("brushed_steel", (0.7, 0.7, 0.72), 0.25, metallic=1.0))
    return o
