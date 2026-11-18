"""Sets for 'The Man Who Sued Himself' (all built in code): mugshot room, 1993 street (day / night), house front door,
courtroom, prison cell + corridor, props (beer bottle, pencil, lawsuit, money bags, $5,000,000, gavel, TV, lamp, trash can)."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
from sued_common import *
import sued_tex as TX
from chars import mat

FONT_B = '/usr/share/fonts/opentype/inter/Inter-Black.otf'


def tex_path(name): return os.path.join(SW, name)


# ------------------------------------------------------------------ materials
def noise_mat(name, c1, c2, scale=8.0, rough=0.7, bump=0.15, detail=6, coords='Object', metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs[coords], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.3; e[0].color = (*c1, 1); e[1].position = 0.7; e[1].color = (*c2, 1)
    nt.links.new(n.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if bump:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def img_mat(name, path, rough=0.6, alpha=False, emission=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    t.extension = 'CLIP' if alpha else 'REPEAT'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if alpha: nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if emission:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emission
    return m


def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def wood_mat(name, c1=(0.3, 0.16, 0.07), c2=(0.2, 0.1, 0.04), scale=3.0, rough=0.45, planks=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 6)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 7; wv.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c2, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs[0]); out = cr.outputs[0]
    if planks:
        br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0; br.offset = 0.0
        br.inputs['Brick Width'].default_value = planks[0]; br.inputs['Row Height'].default_value = planks[1]; br.inputs['Mortar Size'].default_value = 0.004
        br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.85, 0.85, 0.85, 1); br.inputs['Mortar'].default_value = (0.25, 0.25, 0.25, 1)
        sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0])
        cb = nt.nodes.new('ShaderNodeCombineXYZ'); ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
        nt.links.new(sx.outputs['X'], ad.inputs[0]); nt.links.new(sx.outputs['Y'], ad.inputs[1]); nt.links.new(ad.outputs[0], cb.inputs[0]); nt.links.new(sx.outputs['Z'], cb.inputs[1])
        nt.links.new(cb.outputs[0], br.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
        nt.links.new(out, mx.inputs[6]); nt.links.new(br.outputs['Color'], mx.inputs[7]); out = mx.outputs[2]
    nt.links.new(out, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    return m


# ------------------------------------------------------------------ mesh helpers
def box(name, c, s, m=None, bevel=0.0, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])) + Vector(c)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    if m: me.materials.append(m)
    if bevel:
        bv = o.modifiers.new('Bevel', 'BEVEL'); bv.width = bevel; bv.segments = seg; bv.limit_method = 'ANGLE'
    return o


def cyl(name, a, b, r, m=None, seg=16, r2=None):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.name = name
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    if m: o.data.materials.append(m)
    for f in o.data.polygons: f.use_smooth = True
    return o


def sphere(name, c, r, m=None, scale=(1, 1, 1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=c)
    o = bpy.context.object; o.name = name; o.scale = scale
    if m: o.data.materials.append(m)
    for f in o.data.polygons: f.use_smooth = True
    return o


def plane(name, c, w, h, m=None, normal='-Y'):
    """vertical (or horizontal for normal='Z') image plane with UVs 0..1"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    if normal == 'Z': P = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    elif normal == '-Y': P = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]
    elif normal == '+Y': P = [(w / 2, 0, -h / 2), (-w / 2, 0, -h / 2), (-w / 2, 0, h / 2), (w / 2, 0, h / 2)]
    elif normal == '+X': P = [(0, -w / 2, -h / 2), (0, w / 2, -h / 2), (0, w / 2, h / 2), (0, -w / 2, h / 2)]
    else: P = [(0, w / 2, -h / 2), (0, -w / 2, -h / 2), (0, -w / 2, h / 2), (0, w / 2, h / 2)]
    vs = [bm.verts.new(Vector(p) + Vector(c)) for p in P]; f = bm.faces.new(vs)
    for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (u, v)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    if m: me.materials.append(m)
    return o


def text3d(name, body, size, m, extrude=0.02, bevel=0.004, font=FONT_B, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.bevel_depth = bevel
    cu.align_x = align; cu.align_y = 'CENTER'
    try: cu.font = bpy.data.fonts.load(font, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(name, cu); link(o); cu.materials.append(m)
    return o


def parent_keep(child, parent):
    bpy.context.view_layer.update(); mw = child.matrix_world.copy(); child.parent = parent; child.matrix_world = mw


def group(name, objs, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); link(e); bpy.context.view_layer.update()
    for o in objs: parent_keep(o, e)
    e.location = loc; bpy.context.view_layer.update()
    return e


# ------------------------------------------------------------------ props
def beer_bottle(name='Bottle'):
    """brown glass longneck: profile lathe, base at z=0, ~0.235 m tall, label"""
    glass = bpy.data.materials.new('BrownGlass'); glass.use_nodes = True; b = glass.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.35, 0.15, 0.03, 1); b.inputs['Roughness'].default_value = 0.08
    b.inputs['Transmission Weight'].default_value = 0.85; b.inputs['IOR'].default_value = 1.5
    prof = [(0.0, 0.0), (0.03, 0.0), (0.032, 0.006), (0.032, 0.14), (0.028, 0.165), (0.014, 0.195), (0.0125, 0.225), (0.014, 0.228), (0.013, 0.235), (0.0, 0.235)]
    o = lathe(name, prof, glass)
    lab = lathe(name + 'Label', [(0.0326, 0.05), (0.0326, 0.11)], mat('BeerLabel', (0.85, 0.75, 0.3), 0.6), cap=False)
    cap = lathe(name + 'Cap', [(0.0, 0.236), (0.0145, 0.236), (0.0145, 0.227)], mat('Cap', (0.7, 0.68, 0.6), 0.3, 1.0))
    for p in (lab, cap): parent_keep(p, o)
    return o


def lathe(name, prof, m, seg=32, cap=True):
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o); me.materials.append(m); return o


def pencil(name='Pencil', L=0.17):
    """yellow hexagonal pencil along +X, eraser at x=0, tip at x=L"""
    y = mat('PencilYellow', (0.95, 0.65, 0.05), 0.4)
    body = cyl(name, (0.012, 0, 0), (L - 0.025, 0, 0), 0.0045, y, seg=6)
    wood = cyl(name + 'Wood', (L - 0.025, 0, 0), (L - 0.004, 0, 0), 0.0045, mat('PencilWood', (0.85, 0.65, 0.42), 0.6), seg=6, r2=0.0012)
    lead = cyl(name + 'Lead', (L - 0.004, 0, 0), (L, 0, 0), 0.0012, mat('Lead', (0.05, 0.05, 0.05), 0.4), seg=6, r2=0.0002)
    ferr = cyl(name + 'Ferrule', (0.004, 0, 0), (0.012, 0, 0), 0.0048, mat('Ferrule', (0.7, 0.68, 0.6), 0.3, 1.0), seg=12)
    er = cyl(name + 'Eraser', (0.0, 0, 0), (0.004, 0, 0), 0.0045, mat('Eraser', (0.9, 0.45, 0.45), 0.7), seg=12)
    root = bpy.data.objects.new(name + 'Root', None); link(root)
    for p in (body, wood, lead, ferr, er): parent_keep(p, root)
    return root


def paper_sheet(name, png, w=0.216, h=0.279, curl=0.0):
    """letter-size sheet lying flat (normal +Z), text up toward +Y"""
    m = img_mat(name + 'Mat', png, rough=0.8)
    o = plane(name, (0, 0, 0), w, h, m, normal='Z')
    sol = o.modifiers.new('T', 'SOLIDIFY'); sol.thickness = 0.0006
    return o


def money_bag(name='MoneyBag', s=1.0):
    burlap = noise_mat('Burlap', (0.5, 0.38, 0.2), (0.62, 0.5, 0.3), scale=180, rough=0.95, bump=0.4)
    o = sphere(name, (0, 0, 0.17 * s), 0.18 * s, burlap, scale=(1.0, 0.9, 1.0), seg=32)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for v in bm.verts:
        z = v.co.z
        if z < -0.1 * s: v.co.z = -0.1 * s - (z + 0.1 * s) * 0.25           # flat-ish bottom
        if z > 0.1 * s:
            k = min(1.0, (z - 0.1 * s) / (0.08 * s)); v.co.x *= 1 - 0.75 * k; v.co.y *= 1 - 0.75 * k     # gathered neck
    bm.to_mesh(o.data); bm.free()
    bpy.context.view_layer.update()
    lo = min((o.matrix_world @ v.co).z for v in o.data.vertices); o.location.z -= lo
    tie = cyl(name + 'Tie', (0, 0, 0.27 * s), (0, 0, 0.3 * s), 0.05 * s, mat('Rope', (0.35, 0.25, 0.12), 0.9), seg=16)
    top = sphere(name + 'Top', (0, 0, 0.33 * s), 0.07 * s, burlap, scale=(1, 1, 0.7))
    dl = text3d(name + 'Dollar', '$', 0.2 * s, mat('BagDollar', (0.08, 0.35, 0.1), 0.5), extrude=0.004, bevel=0.001)
    dl.rotation_euler = (math.pi / 2, 0, 0); dl.location = (0, -0.172 * s, 0.17 * s)
    for p in (tie, top, dl): parent_keep(p, o)
    o.location.z = 0; bpy.context.view_layer.update()
    lo = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    root = bpy.data.objects.new(name + 'Root', None); link(root); parent_keep(o, root); o.location.z -= lo
    return root


def big_money_text(name='FiveMillion'):
    gold = mat('MoneyGold', (0.95, 0.72, 0.18), 0.25, 1.0)
    green = mat('MoneyGreen', (0.08, 0.55, 0.15), 0.35)
    t = text3d(name, '$5,000,000', 0.5, green, extrude=0.08, bevel=0.012)
    t.data.materials.append(gold)
    t.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    return t


def crt_tv(name='TV'):
    shell = mat('TVShell', (0.12, 0.12, 0.13), 0.5)
    body = box(name, (0, 0, 0.21), (0.5, 0.45, 0.42), shell, bevel=0.02)
    scr = box(name + 'Screen', (0, -0.226, 0.23), (0.38, 0.006, 0.29), mat('TVScreen', (0.04, 0.06, 0.06), 0.1), bevel=0.01)
    knobs = [cyl(name + 'Knob', (0.215, -0.226, z), (0.215, -0.24, z), 0.012, mat('TVKnob', (0.5, 0.5, 0.5), 0.4, 0.5)) for z in (0.3, 0.24)]
    ant = [cyl(name + 'Ant', (sx * 0.03, 0.05, 0.42), (sx * 0.2, 0.08, 0.68), 0.004, mat('Chrome', (0.8, 0.8, 0.8), 0.15, 1.0)) for sx in (-1, 1)]
    root = bpy.data.objects.new(name + 'Root', None); link(root)
    for p in [body, scr] + knobs + ant: parent_keep(p, root)
    return root


def floor_lamp(name='Lamp', h=1.5):
    brass = mat('LampBrass', (0.7, 0.55, 0.25), 0.3, 1.0)
    base = cyl(name + 'Base', (0, 0, 0), (0, 0, 0.03), 0.13, brass, seg=24)
    pole = cyl(name, (0, 0, 0.03), (0, 0, h - 0.2), 0.012, brass)
    shade = cyl(name + 'Shade', (0, 0, h - 0.3), (0, 0, h), 0.2, mat('Shade', (0.92, 0.85, 0.65), 0.8), seg=24, r2=0.12)
    root = bpy.data.objects.new(name + 'Root', None); link(root)
    for p in (base, pole, shade): parent_keep(p, root)
    return root


def gavel(name='Gavel'):
    """head along X, handle along -Y from the head centre; origin at the head centre"""
    w = wood_mat('GavelWood', (0.35, 0.17, 0.06), (0.22, 0.1, 0.03), scale=6, rough=0.3)
    head = cyl(name, (-0.065, 0, 0), (0.065, 0, 0), 0.03, w, seg=24)
    for sx in (-1, 1): parent_keep(cyl(name + 'Band', (sx * 0.045, 0, 0), (sx * 0.052, 0, 0), 0.0315, mat('GavelBand', (0.75, 0.6, 0.25), 0.3, 1.0), seg=24), head)
    handle = cyl(name + 'Handle', (0, -0.02, 0), (0, -0.25, 0), 0.011, w, seg=12, r2=0.013)
    root = bpy.data.objects.new(name + 'Root', None); link(root)
    parent_keep(head, root); parent_keep(handle, root)
    return root


def sound_block(name='SoundBlock'):
    return cyl(name, (0, 0, 0), (0, 0, 0.03), 0.07, wood_mat('BlockWood', (0.3, 0.15, 0.06), (0.2, 0.09, 0.03)), seg=32)


def trash_can(name='TrashCan'):
    m = mat('CanMetal', (0.35, 0.36, 0.38), 0.35, 0.8)
    o = lathe(name, [(0.0, 0.0), (0.15, 0.0), (0.18, 0.45), (0.185, 0.46), (0.17, 0.46)], m, seg=40)
    sol = o.modifiers.new('S', 'SOLIDIFY'); sol.thickness = 0.004
    return o


def light_bulb(name='Bulb'):
    glass = emit_mat('BulbGlow', (1.0, 0.92, 0.6), 0.0)
    g = sphere(name, (0, 0, 0.06), 0.06, glass, scale=(1, 1, 1.15))
    base = cyl(name + 'Base', (0, 0, -0.01), (0, 0, -0.06), 0.028, mat('BulbBase', (0.7, 0.7, 0.65), 0.3, 1.0), seg=20)
    parent_keep(base, g)
    return g


# ------------------------------------------------------------------ sets
def mugshot_set():
    TX.height_chart(tex_path('height_chart.jpg')); TX.placard(tex_path('placard.jpg'))
    wall = plane('MugWall', (0, 0.55, 1.5), 3.2, 3.0, img_mat('HeightChart', tex_path('height_chart.jpg'), 0.85))
    box('MugWallBack', (0, 0.6, 1.6), (9.0, 0.08, 3.2), noise_mat('Block', (0.52, 0.54, 0.52), (0.58, 0.6, 0.58), scale=2, rough=0.9, bump=0.03))
    fl = box('MugFloor', (0, -3.0, -0.02), (10, 12, 0.04), noise_mat('Lino', (0.3, 0.3, 0.32), (0.36, 0.36, 0.38), scale=3, rough=0.6, bump=0.02))
    box('MugCeil', (0, -3.0, 3.2), (10, 12, 0.05), mat('MugCeilM', (0.7, 0.7, 0.7), 0.8))
    plac = box('Placard', (0, 0, 0), (0.42, 0.012, 0.22), mat('PlacardEdge', (0.05, 0.05, 0.05), 0.5), bevel=0.003)
    face = plane('PlacardFace', (0, -0.0065, 0), 0.41, 0.213, img_mat('PlacardTex', tex_path('placard.jpg'), 0.6), normal='-Y'); parent_keep(face, plac)
    sub_poster((-2.3, 0.552, 2.25), '-Y'); sub_poster((2.35, 0.552, 1.55), '-Y', 0.6)
    return dict(wall=wall, floor=fl, placard=plac)


def house(c, w, d, h, wall_m, roof_m, trim_m, yaw=0.0, name='House', door=False, lit=False, seed=0):
    """1990s suburban house: siding box, gable roof, windows, front door facing -Y (local)"""
    rng = random.Random(seed); parts = []
    parts.append(box(name, (0, 0, h / 2), (w, d, h), wall_m))
    bm = bmesh.new(); o_ = 0.35; rh = 1.6
    a = [bm.verts.new(p) for p in ((-w / 2 - o_, -d / 2 - o_, h), (w / 2 + o_, -d / 2 - o_, h), (w / 2 + o_, 0, h + rh), (-w / 2 - o_, 0, h + rh),
                                   (-w / 2 - o_, d / 2 + o_, h), (w / 2 + o_, d / 2 + o_, h))]
    bm.faces.new((a[0], a[1], a[2], a[3])); bm.faces.new((a[3], a[2], a[5], a[4]))
    g1 = [bm.verts.new(p) for p in ((-w / 2, -d / 2, h), (-w / 2, d / 2, h), (-w / 2, 0, h + rh * 0.93))]; bm.faces.new(g1)
    g2 = [bm.verts.new(p) for p in ((w / 2, d / 2, h), (w / 2, -d / 2, h), (w / 2, 0, h + rh * 0.93))]; bm.faces.new(g2)
    me = bpy.data.meshes.new(name + 'Roof'); bm.to_mesh(me); bm.free(); me.materials.append(roof_m); me.materials.append(wall_m)
    for f in me.polygons: f.material_index = 1 if abs(f.normal.x) > 0.9 else 0
    ro = bpy.data.objects.new(name + 'Roof', me); link(ro); so = ro.modifiers.new('S', 'SOLIDIFY'); so.thickness = 0.08; parts.append(ro)
    glass = emit_mat('WinLit', (1.0, 0.75, 0.4), 2.5) if lit else mat('WinGlass', (0.05, 0.07, 0.09), 0.08)
    nx = max(2, int(w // 2.4))
    for i in range(nx):
        x = -w / 2 + (i + 0.5) * w / nx
        if door and abs(x) < 0.9: continue
        parts.append(box(name + 'Win', (x, -d / 2 - 0.01, 1.45), (0.95, 0.03, 1.15), glass))
        parts.append(box(name + 'WinTrim', (x, -d / 2 - 0.02, 1.45), (1.1, 0.02, 1.3), trim_m))
        for sx in (-1, 1): parts.append(box(name + 'Shutter', (x + sx * 0.66, -d / 2 - 0.03, 1.45), (0.3, 0.03, 1.3), roof_m))
    root = group(name + 'Root', parts)
    root.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(yaw, 4, 'Z')
    return root


def siding_mat(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1 / 0.2; nt.links.new(sep.outputs['Z'], mul.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(mul.outputs[0], fr.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = tuple(c * 0.72 for c in col) + (1,); cr.color_ramp.elements[1].position = 0.12
    cr.color_ramp.elements[1].color = (*col, 1); nt.links.new(fr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3; nt.links.new(fr.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.7
    return m


def streetlight(loc, yaw, night, name='StreetLight', h=6.5):
    """cobra-head street light on a grey pole; arm points along local -X (over the road)"""
    pm = mat('PoleGrey', (0.45, 0.46, 0.47), 0.5, 0.6)
    pole = cyl(name, (0, 0, 0), (0, 0, h), 0.08, pm, r2=0.06)
    arm = cyl(name + 'Arm', (0, 0, h - 0.3), (-1.6, 0, h), 0.04, pm)
    head = box(name + 'Head', (-1.75, 0, h - 0.02), (0.6, 0.25, 0.14), pm, bevel=0.03)
    lens = box(name + 'Lens', (-1.75, 0, h - 0.1), (0.5, 0.2, 0.02), emit_mat('SodiumLens' + name, (1.0, 0.72, 0.38), 25.0 if night else 0.0))
    parts = [pole, arm, head, lens]
    root = group(name + 'Root', parts); root.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    if night:
        bpy.context.view_layer.update()
        p = root.matrix_world @ Vector((-1.75, 0, h - 0.2))
        spot(name + 'Spot', p, p + Vector((0, 0, -1)), 2600, 130, 0.7, (1.0, 0.74, 0.45), radius=0.2)
    return root


def lamp_post(loc, night, name='LampPost', h=3.6):
    """classic ornamental lamp post (Robert catches himself on it in C); pole radius 0.055"""
    blk = mat('LampBlack', (0.03, 0.035, 0.03), 0.35, 0.7)
    base = cyl(name + 'Base', (0, 0, 0), (0, 0, 0.5), 0.13, blk, seg=8, r2=0.08)
    pole = cyl(name, (0, 0, 0.5), (0, 0, h - 0.4), 0.055, blk, seg=20)
    cage = cyl(name + 'Cage', (0, 0, h - 0.45), (0, 0, h - 0.05), 0.16, blk, seg=8, r2=0.2)
    globe = cyl(name + 'Globe', (0, 0, h - 0.42), (0, 0, h - 0.08), 0.145, emit_mat('LampGlobe', (1.0, 0.85, 0.6), 18.0 if night else 0.2), seg=8, r2=0.185)
    cap = cyl(name + 'Cap', (0, 0, h - 0.05), (0, 0, h + 0.12), 0.22, blk, seg=8, r2=0.02)
    root = group(name + 'Root', [base, pole, cage, globe, cap]); root.location = loc
    if night: point(name + 'Light', Vector(loc) + Vector((0, 0, h - 0.25)), 900, 0.12, (1.0, 0.8, 0.55))
    return root


def car_90s(loc, yaw, col, name='Car'):
    paint = mat('CarPaint' + name, col, 0.25, 0.4); dark = mat('CarDark', (0.02, 0.02, 0.025), 0.4); glass = mat('CarGlass', (0.04, 0.05, 0.06), 0.05)
    chrome = mat('Chrome2', (0.8, 0.8, 0.8), 0.15, 1.0)
    parts = [box(name, (0, 0, 0.55), (4.7, 1.75, 0.6), paint, bevel=0.06),
             box(name + 'Cabin', (-0.2, 0, 1.08), (2.5, 1.62, 0.5), glass, bevel=0.05),
             box(name + 'Roof', (-0.2, 0, 1.34), (2.2, 1.6, 0.04), paint, bevel=0.02),
             box(name + 'Bumper', (2.38, 0, 0.42), (0.08, 1.78, 0.18), chrome, bevel=0.02),
             box(name + 'BumperR', (-2.38, 0, 0.42), (0.08, 1.78, 0.18), chrome, bevel=0.02)]
    for x in (1.45, -1.45):
        for y in (0.82, -0.82):
            w = cyl(name + 'Wheel', (x, y - 0.11, 0.33), (x, y + 0.11, 0.33), 0.33, dark, seg=24); parts.append(w)
    for y in (0.6, -0.6): parts.append(box(name + 'Head', (2.36, y, 0.62), (0.04, 0.35, 0.16), mat('Headlamp', (0.9, 0.9, 0.85), 0.1)))
    root = group(name + 'Root', parts); root.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    return root


def payphone(loc, yaw, name='Payphone'):
    m = mat('PhoneSteel', (0.6, 0.62, 0.64), 0.35, 0.8)
    parts = [cyl(name + 'Post', (0, 0, 0), (0, 0, 1.2), 0.05, m), box(name, (0, 0, 1.5), (0.45, 0.35, 0.7), m, bevel=0.02),
             box(name + 'Sign', (0, 0, 1.95), (0.45, 0.35, 0.18), mat('PhoneBlue', (0.05, 0.15, 0.55), 0.4), bevel=0.01),
             box(name + 'Unit', (0, -0.18, 1.45), (0.3, 0.06, 0.45), mat('PhoneBlack', (0.05, 0.05, 0.05), 0.4), bevel=0.01)]
    root = group(name + 'Root', parts); root.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z'); return root


def tree(loc, h=6.0, seed=1, name='Tree'):
    rng = random.Random(seed)
    trunk = cyl(name, (0, 0, 0), (0, 0, h * 0.55), 0.18, noise_mat('Bark', (0.2, 0.14, 0.09), (0.28, 0.2, 0.13), scale=20, rough=0.9, bump=0.4), r2=0.12)
    leaf = noise_mat('Leaves' + str(seed % 3), (0.08, 0.2, 0.05), (0.18, 0.32, 0.08), scale=6, rough=0.9, bump=0.5)
    parts = [trunk]
    for k in range(6):
        c = (rng.uniform(-1, 1), rng.uniform(-1, 1), h * rng.uniform(0.6, 0.85))
        s = sphere(name + 'Crown', c, h * rng.uniform(0.18, 0.26), leaf, seg=16)
        d = s.modifiers.new('D', 'DISPLACE'); tx = bpy.data.textures.new('crown', 'CLOUDS'); tx.noise_scale = 0.6; d.texture = tx; d.strength = 0.5
        parts.append(s)
    return group(name + 'Root', parts, loc)


def street_set(night=False, length=70.0, seed=3):
    """1993 suburban street. Road along +Y (x in [-4, 4]); Robert walks on the east sidewalk (x ~ 5.2) toward +Y.
    returns dict with sidewalk x, curb height, lamp post position"""
    rng = random.Random(seed)
    asphalt = noise_mat('Asphalt', (0.06, 0.06, 0.065), (0.11, 0.11, 0.11), scale=6, rough=0.85, bump=0.12)
    conc = noise_mat('Concrete', (0.48, 0.47, 0.44), (0.58, 0.57, 0.53), scale=5, rough=0.8, bump=0.05)
    grass = noise_mat('Lawn', (0.1, 0.2, 0.05), (0.2, 0.32, 0.08), scale=14, rough=0.95, bump=0.3)
    y0, y1 = -length / 2, length / 2
    box('Road', (0, 0, -0.05), (8.0, length, 0.1), asphalt)
    yl = mat('RoadYellow', (0.85, 0.65, 0.1), 0.6)
    for k in range(int(length // 4)):
        box('Dash', (0, y0 + 2 + k * 4, 0.002), (0.12, 2.0, 0.004), yl)
    SW_X = 5.3; CURB = 0.15
    for sx in (-1, 1):
        box('Curb', (sx * 4.08, 0, CURB / 2 - 0.05), (0.16, length, CURB + 0.1), conc)
        box('Sidewalk', (sx * 5.4, 0, CURB / 2 - 0.05), (2.5, length, CURB + 0.1), conc)
        for k in range(int(length // 1.5)):
            box('Joint', (sx * 5.4, y0 + k * 1.5, CURB + 0.0005), (2.5, 0.012, 0.002), mat('Joint', (0.3, 0.3, 0.28), 0.9))
        box('Lawn', (sx * 15.0, 0, CURB / 2 - 0.05), (16.7, length, CURB + 0.1), grass)
    walls = [(0.85, 0.82, 0.7), (0.62, 0.72, 0.8), (0.9, 0.88, 0.82), (0.75, 0.8, 0.66), (0.86, 0.72, 0.6)]
    roofs = [noise_mat('Shingle', (0.15, 0.14, 0.14), (0.22, 0.2, 0.19), scale=30, rough=0.9, bump=0.3),
             noise_mat('Shingle2', (0.3, 0.18, 0.12), (0.38, 0.24, 0.16), scale=30, rough=0.9, bump=0.3)]
    trim = mat('Trim', (0.92, 0.92, 0.9), 0.5)
    sid = [siding_mat(f'Siding{i}', w) for i, w in enumerate(walls)]
    y = y0 + 4
    while y < y1 - 4:
        for sx in (-1, 1):
            w = rng.uniform(9, 12); k = rng.randrange(len(walls))
            house((sx * 17.5, y, CURB), w, 8.0, 3.0, sid[k], roofs[rng.random() < 0.4], trim, yaw=0 if sx > 0 else math.pi, name='House',
                  lit=night and rng.random() < 0.6, seed=rng.randrange(99))
            box('Drive', (sx * 10.5, y + w / 2 + 1.2, CURB + 0.004), (6.0, 3.0, 0.01), conc)
            if rng.random() < 0.5: tree((sx * 8.0, y + rng.uniform(-3, 3), CURB), rng.uniform(5, 7.5), seed=rng.randrange(99))
        y += 14.0
    lights = []
    for k, yy in enumerate(np.arange(y0 + 6, y1, 16.0)):
        for sx in (1, -1):
            lights.append(streetlight((sx * 4.45, yy + (8 if sx < 0 else 0), CURB), 0 if sx > 0 else math.pi, night, name=f'SL{k}{sx}'))
    for i, (yy, col) in enumerate(((-14, (0.55, 0.05, 0.05)), (9, (0.15, 0.25, 0.45)), (24, (0.75, 0.72, 0.65)))):
        car_90s((-3.0, yy, 0.0), math.pi / 2, col, name=f'Car{i}')
    payphone((6.4, -9.0, CURB), 0, 'Payphone')
    box('Mailbox', (6.45, 15, CURB + 0.6), (0.45, 0.5, 1.2), mat('USPSBlue', (0.08, 0.15, 0.4), 0.4), bevel=0.05)
    lp = Vector((4.55, 6.0, CURB))
    lamp_post(lp, night)
    if night:
        world_hdr('qwantani_night_puresky_4k.hdr', 0.05, rot=0.3)
        area('MoonS', (-20, -10, 20), (0, 0, 0), 4500, 14, (0.6, 0.7, 1.0))
    else:
        world_hdr('evening_road_01_puresky_4k.hdr', 1.0, rot=2.2)
        sun(4.0, (-0.45, 0.5, -0.75), (1.0, 0.92, 0.82), angle=1.5)
    for k_, (x, y, yw, sc_) in enumerate(((9.0, 1.5, -1.3, 0.5), (-8.8, -7.0, 1.3, 0.55), (9.3, 13.0, -1.2, 0.45), (-9.0, 19.0, 1.4, 0.5), (8.9, -12.5, -1.4, 0.5))):
        sub_sign(Vector((x, y, CURB)), yw, sc_, name=f'SubSign{k_}')
    return dict(sidewalk_x=SW_X, curb=CURB, lamp_post=lp)


def house_front_set(night=True):
    """house with a front door at y=0 (door plane), path from the sidewalk (y=-8) to the porch; door hinged at x=-0.45, opens inward (+Y)"""
    conc = noise_mat('PathConc', (0.45, 0.44, 0.42), (0.55, 0.54, 0.5), scale=5, rough=0.85, bump=0.05)
    grass = noise_mat('Lawn2', (0.08, 0.16, 0.05), (0.16, 0.26, 0.07), scale=14, rough=0.95, bump=0.3)
    box('Yard', (0, -6, -0.05), (30, 14, 0.1), grass)
    box('Path', (0, -4.6, 0.005), (1.2, 7.2, 0.02), conc)
    STEP = 0.17
    box('Step1', (0, -1.15, STEP / 2), (1.8, 0.35, STEP), conc)
    box('Porch', (0, -0.48, STEP), (3.0, 1.0, 2 * STEP), conc)
    PZ = 2 * STEP
    wall = siding_mat('HouseSiding', (0.82, 0.8, 0.68)); trim = mat('Trim2', (0.92, 0.92, 0.9), 0.5)
    W, D, H = 11.0, 8.0, 3.2
    # facade with a door hole (x in [-0.45, 0.45], z < PZ + 2.05)
    dw, dh = 0.9, 2.05
    box('FacadeL', (-(W / 2 + dw / 2) / 2, 0.1, H / 2), (W / 2 - dw / 2, 0.2, H), wall)
    box('FacadeR', ((W / 2 + dw / 2) / 2, 0.1, H / 2), (W / 2 - dw / 2, 0.2, H), wall)
    box('FacadeTop', (0, 0.1, (PZ + dh + H) / 2), (dw, 0.2, H - PZ - dh), wall)
    box('FacadeLow', (0, 0.1, PZ / 2), (dw, 0.2, PZ), conc)
    box('HouseBody', (0, D / 2 + 0.2, H / 2), (W, D, H), wall)
    for o in [o for o in bpy.data.objects if o.name == 'HouseBody']: o.hide_render = True        # (the interior is visible through the door)
    # interior hallway behind the door
    box('HallFloor', (0, 2.0, PZ - 0.01), (2.4, 3.6, 0.02), wood_mat('HallFloor', (0.35, 0.2, 0.1), (0.25, 0.13, 0.06), planks=(0.9, 0.12)))
    for sx in (-1, 1): box('HallWall', (sx * 1.2, 2.0, H / 2), (0.05, 3.6, H), mat('HallPaint', (0.75, 0.68, 0.55), 0.8))
    box('HallBack', (0, 3.8, H / 2), (2.4, 0.05, H), mat('HallPaint2', (0.7, 0.62, 0.5), 0.8))
    box('HallCeil', (0, 2.0, PZ + 2.5), (2.4, 3.6, 0.05), mat('Ceil', (0.85, 0.85, 0.82), 0.8))
    # roof (gable along X)
    roof_m = noise_mat('Shingle3', (0.14, 0.13, 0.13), (0.22, 0.2, 0.19), scale=30, rough=0.9, bump=0.3)
    bm = bmesh.new(); o_ = 0.4; rh = 1.8
    a = [bm.verts.new(p) for p in ((-W / 2 - o_, -o_, H), (W / 2 + o_, -o_, H), (W / 2 + o_, D / 2, H + rh), (-W / 2 - o_, D / 2, H + rh))]
    bm.faces.new(a); me = bpy.data.meshes.new('FrontRoof'); bm.to_mesh(me); bm.free(); me.materials.append(roof_m)
    r = bpy.data.objects.new('FrontRoof', me); link(r); r.modifiers.new('S', 'SOLIDIFY').thickness = 0.1
    # casing, windows
    for (c, s) in (((-dw / 2 - 0.05, -0.02, PZ + dh / 2), (0.1, 0.06, dh + 0.1)), ((dw / 2 + 0.05, -0.02, PZ + dh / 2), (0.1, 0.06, dh + 0.1)),
                   ((0, -0.02, PZ + dh + 0.05), (dw + 0.2, 0.06, 0.1))):
        box('DoorCasing', c, s, trim)
    glass = emit_mat('WinLit2', (1.0, 0.72, 0.4), 1.2) if not night else mat('WinDark', (0.03, 0.04, 0.05), 0.08)
    for x in (-3.2, 3.2):
        box('FrontWin', (x, -0.01, 1.7), (1.4, 0.03, 1.2), glass); box('FrontWinTrim', (x, -0.02, 1.7), (1.55, 0.02, 1.35), trim)
        for sx in (-1, 1): box('FrontShutter', (x + sx * 0.9, -0.03, 1.7), (0.35, 0.03, 1.35), mat('ShutterGreen', (0.08, 0.2, 0.12), 0.6))
    # the door: hinge at x = -dw/2, leaf in the door hole, opens inward (+Y)
    hinge = bpy.data.objects.new('DoorHinge', None); link(hinge); hinge.location = (-dw / 2, 0.06, PZ); bpy.context.view_layer.update()
    paint = noise_mat('FrontDoorPaint', (0.45, 0.06, 0.05), (0.5, 0.08, 0.06), scale=4, rough=0.4, bump=0.02)
    th = 0.045
    leaf = box('DoorLeaf', (0, 0.06, PZ + dh / 2), (dw - 0.01, th, dh - 0.01), paint, bevel=0.004)
    pn = [box('DoorPanel', (0, 0.06 - th / 2 - 0.005, PZ + zc), (dw - 0.25, 0.012, ph), paint, bevel=0.005) for zc, ph in ((0.55, 0.7), (1.45, 0.8))]
    knob = sphere('DoorKnob', (dw / 2 - 0.08, 0.06 - th / 2 - 0.04, PZ + 0.98), 0.03, mat('KnobBrass', (0.62, 0.47, 0.22), 0.22, 1.0))
    for p in [leaf, knob] + pn: parent_keep(p, hinge)
    porch_light = box('PorchLight', (0.75, -0.06, PZ + 1.9), (0.14, 0.1, 0.24), emit_mat('PorchGlow', (1.0, 0.8, 0.5), 8.0 if night else 0.5))
    if night:
        point('PorchLamp', (0.75, -0.3, PZ + 1.9), 120, 0.08, (1.0, 0.78, 0.5))
        point('HallLamp', (0, 2.2, PZ + 2.3), 60, 0.15, (1.0, 0.82, 0.6))
        world_hdr('qwantani_night_puresky_4k.hdr', 0.012, rot=0.3)
        area('Moon', (-6, -8, 7), (0, 0, 1), 40, 6, (0.55, 0.65, 1.0))
        streetlight((-4.0, -8.4, 0.0), math.pi, True, name='SLH', h=6.5)
    else:
        world_hdr('evening_road_01_puresky_4k.hdr', 1.0, rot=2.2)
    for x in (-4.5, 4.5): tree((x, -5.5, 0.0), 6.0, seed=int(x + 10))
    box('Hedge', (-3.0, -0.6, 0.4), (3.0, 0.8, 0.8), noise_mat('Hedge', (0.05, 0.14, 0.04), (0.1, 0.22, 0.06), scale=12, rough=0.95, bump=0.6))
    box('Hedge', (3.0, -0.6, 0.4), (3.0, 0.8, 0.8), bpy.data.materials['Hedge'])
    # inside, by the door: the TV and floor lamp he steals
    tv = crt_tv('TV'); tv.location = (0.7, 1.6, PZ)
    lamp = floor_lamp('StolenLamp'); lamp.location = (-0.75, 1.9, PZ)
    sub_poster((-2.0, -0.006, 1.35), '-Y', 0.6); sub_sign(Vector((3.3, -3.6, 0.0)), -0.4, 0.5)
    return dict(hinge=hinge, porch_z=PZ, step=STEP, door_w=dw, tv=tv, lamp=lamp)


def courtroom_set():
    """courtroom facing -Y: judge's bench at y=+3 on a platform; gallery toward -Y. Judge sits at (0, 3.6, PZ)"""
    TX.emblem(tex_path('emblem.png')); TX.nameplate(tex_path('nameplate.jpg'))
    panel = wood_mat('Paneling', (0.26, 0.13, 0.05), (0.17, 0.08, 0.03), scale=2.5, rough=0.4, planks=(0.6, 3.0))
    dark = wood_mat('BenchWood', (0.3, 0.15, 0.06), (0.2, 0.09, 0.03), scale=3, rough=0.35)
    plaster = noise_mat('CourtPlaster', (0.82, 0.8, 0.74), (0.88, 0.86, 0.8), scale=3, rough=0.85, bump=0.02)
    floor = wood_mat('CourtFloor', (0.4, 0.24, 0.12), (0.3, 0.17, 0.08), planks=(1.2, 0.15))
    RW, RD, RH = 10.0, 14.0, 5.0
    box('CourtFloor', (0, -2, -0.02), (RW, RD, 0.04), floor)
    box('CourtBack', (0, 5.0, RH / 2), (RW, 0.1, RH), plaster)
    box('CourtWainscot', (0, 4.94, 1.3), (RW, 0.04, 2.6), panel)
    for sx in (-1, 1):
        box('CourtSide', (sx * RW / 2, -2, RH / 2), (0.1, RD, RH), plaster)
        box('CourtSideWains', (sx * (RW / 2 - 0.04), -2, 0.6), (0.04, RD, 1.2), panel)
    box('CourtCeil', (0, -2, RH), (RW, RD, 0.1), mat('CourtCeilM', (0.9, 0.9, 0.88), 0.8))
    PZ = 0.55
    box('BenchPlatform', (0, 3.6, PZ / 2), (5.0, 2.6, PZ), dark)
    box('BenchFront', (0, 2.55, 0.62), (3.6, 0.12, 1.24), panel, bevel=0.01)
    box('BenchTop', (0, 2.85, 1.26), (3.8, 0.75, 0.06), dark, bevel=0.01)
    for sx in (-1, 1): box('BenchSide', (sx * 1.8, 2.85, 0.62), (0.12, 0.7, 1.24), panel, bevel=0.01)
    np_ = plane('Nameplate', (0, 2.48, 0.95), 0.9, 0.22, img_mat('NameplateTex', tex_path('nameplate.jpg'), 0.4), normal='-Y')
    em = plane('Emblem', (0, 4.88, 3.4), 1.5, 1.5, img_mat('EmblemTex', tex_path('emblem.png'), 0.45, alpha=True), normal='-Y')
    # judge's chair (high back leather)
    leather = mat('Leather', (0.05, 0.03, 0.02), 0.35)
    box('JudgeSeat', (0, 3.62, PZ + 0.48), (0.6, 0.36, 0.1), leather, bevel=0.03)
    box('JudgeBackrest', (0, 3.8, PZ + 1.0), (0.62, 0.12, 0.95), leather, bevel=0.04)
    cyl('JudgeChairPost', (0, 3.48, PZ), (0, 3.48, PZ + 0.43), 0.035, mat('ChairSteel', (0.3, 0.3, 0.3), 0.3, 1.0))
    sb = sound_block(); sb.location = (0.62, 2.72, 1.29)
    gv = gavel(); gv.location = (0.62, 2.72, 1.29 + 0.03 + 0.03); gv.rotation_euler = (0, 0, math.radians(30))
    papers = box('BenchPapers', (-0.5, 2.85, 1.292), (0.3, 0.36, 0.006), mat('Paper', (0.92, 0.91, 0.86), 0.8))
    can = trash_can(); can.location = (-1.25, 4.1, PZ)
    # flags (generic), rail, tables, gallery benches
    for sx in (-1, 1):
        cyl('FlagPole', (sx * 2.6, 4.6, PZ), (sx * 2.6, 4.6, PZ + 2.6), 0.02, mat('PoleGold', (0.75, 0.6, 0.25), 0.3, 1.0))
        f = box('Flag', (sx * 2.6 + sx * 0.0, 4.55, PZ + 2.0), (0.04, 0.9, 1.0), mat('FlagBlue', (0.08, 0.12, 0.35), 0.8) if sx < 0 else mat('FlagWhite', (0.85, 0.82, 0.72), 0.8))
        d = f.modifiers.new('W', 'SIMPLE_DEFORM'); d.deform_method = 'BEND'; d.angle = math.radians(25); d.deform_axis = 'Z'
    box('Rail', (0, -0.3, 0.45), (RW - 0.4, 0.08, 0.9), dark, bevel=0.01)
    for sx in (-1, 1): box('CounselTable', (sx * 2.2, 0.9, 0.38), (2.0, 0.9, 0.06), dark, bevel=0.01)
    for k in range(4):
        for sx in (-1, 1): box('GalleryBench', (sx * 2.4, -1.8 - k * 1.4, 0.4), (3.6, 0.45, 0.08), dark, bevel=0.01); box('GalleryBack', (sx * 2.4, -1.6 - k * 1.4, 0.75), (3.6, 0.06, 0.6), dark, bevel=0.01)
    for x in (-3, 0, 3):
        for y in (-5, 0, 3):
            box('CourtLight', (x, y, RH - 0.06), (0.8, 0.8, 0.04), emit_mat('CourtPanel', (1.0, 0.95, 0.85), 2.5))
    world_color((0.6, 0.6, 0.6), 0.12)
    area('CourtKey', (0, -1.0, RH - 0.3), (0, 3.5, 1.4), 420, 4.0, (1.0, 0.94, 0.85))
    area('CourtFill', (0, 1.5, RH - 0.3), (0, 3.5, 0), 140, 6.0, (1.0, 0.95, 0.88))
    sub_poster((4.94, 0.6, 2.2), '-X', 0.8); sub_poster((-4.94, -3.0, 2.3), '+X', 0.8); sub_poster((3.4, 4.94, 2.9), '-Y', 0.7)
    return dict(PZ=PZ, judge_seat=Vector((0, 3.48, PZ + 0.53)), bench_top=1.29, gavel=gv, block=sb, can=can, papers=papers)


def cell_set():
    """cell: interior x in [-1.1, 1.1], y in [-1.5, 1.5] (bars at y=-1.5, corridor y<-1.5), floor z=0.
    sliding barred door at x in [-1.0, -0.2] slides toward -X."""
    TX.emblem(tex_path('emblem.png'))
    block = noise_mat('CellBlock', (0.5, 0.52, 0.48), (0.58, 0.6, 0.55), scale=2.5, rough=0.85, bump=0.05)
    paint = mat('CellPaint', (0.62, 0.66, 0.6), 0.8)
    conc = noise_mat('CellFloor', (0.38, 0.38, 0.37), (0.46, 0.46, 0.44), scale=5, rough=0.7, bump=0.05)
    steel = mat('BarSteel', (0.2, 0.21, 0.22), 0.35, 0.9)
    H = 2.6
    box('CellFloor', (0, -1.8, -0.02), (6.0, 6.6, 0.04), conc)
    box('CellBack', (0, 1.55, H / 2), (2.4, 0.1, H), block)
    for sx in (-1, 1): box('CellSide', (sx * 1.15, 0, H / 2), (0.1, 3.1, H), block)
    box('CellCeil', (0, -1.0, H), (6, 5, 0.06), mat('CellCeilM', (0.6, 0.6, 0.58), 0.8))
    box('CellWainscot', (0, 1.49, 0.6), (2.2, 0.02, 1.2), paint)
    # bars
    bars = []
    for x in np.arange(-1.05, 1.06, 0.13):
        if -1.0 <= x <= -0.2: continue
        bars.append(cyl('Bar', (x, -1.5, 0.07), (x, -1.5, H), 0.016, steel, seg=10))
    box('BarTop', (0, -1.5, H - 0.05), (2.2, 0.06, 0.1), steel); box('BarBottom', (0.4, -1.5, 0.095), (1.4, 0.06, 0.05), steel)
    for x in (-1.08, 1.08): box('BarPost', (x, -1.5, H / 2), (0.06, 0.06, H), steel)
    box('BarMid', (0.4, -1.5, 1.1), (1.4, 0.04, 0.05), steel)
    door = bpy.data.objects.new('CellDoor', None); link(door); door.location = (-0.6, -1.56, 0); bpy.context.view_layer.update()
    dp = []
    for x in np.arange(-0.36, 0.37, 0.13): dp.append(cyl('DoorBar', (x, -0.045, 0.06), (x, -0.045, H - 0.12), 0.016, steel, seg=10))
    dp += [box('DoorRail', (0, -0.045, H - 0.14), (0.8, 0.05, 0.06), steel), box('DoorRail', (0, -0.045, 0.06), (0.8, 0.05, 0.06), steel),
           box('DoorRail', (0, -0.045, 1.1), (0.8, 0.04, 0.05), steel), box('DoorLock', (0.36, -0.06, 1.1), (0.1, 0.07, 0.18), steel)]
    for p in dp: p.location += door.location; parent_keep(p, door)
    # cot (right wall), desk + stool (left wall), toilet (back right)
    frame = mat('CotFrame', (0.3, 0.32, 0.3), 0.4, 0.8)
    cx, cy = 0.68, 0.35
    box('CotFrame', (cx, cy, 0.4), (0.75, 1.95, 0.05), frame)
    for dx in (-0.33, 0.33):
        for dy in (-0.92, 0.92): box('CotLeg', (cx + dx, cy + dy, 0.19), (0.04, 0.04, 0.38), frame)
    box('Mattress', (cx, cy, 0.475), (0.72, 1.9, 0.1), noise_mat('Mattress', (0.55, 0.6, 0.62), (0.62, 0.66, 0.68), scale=30, rough=0.9, bump=0.1), bevel=0.04, seg=3)
    box('Blanket', (cx, cy - 0.35, 0.53), (0.74, 1.0, 0.03), noise_mat('Blanket', (0.3, 0.3, 0.26), (0.36, 0.36, 0.3), scale=60, rough=0.95, bump=0.2), bevel=0.012, seg=2)
    box('Pillow', (cx, cy + 0.75, 0.56), (0.5, 0.3, 0.08), mat('Pillow', (0.86, 0.86, 0.84), 0.9), bevel=0.035, seg=3)
    box('Desk', (-0.85, 0.6, 0.74), (0.45, 0.7, 0.04), mat('DeskSteel', (0.42, 0.44, 0.42), 0.4, 0.7))
    box('DeskBracket', (-1.08, 0.6, 0.6), (0.04, 0.6, 0.24), mat('DeskSteel2', (0.42, 0.44, 0.42), 0.4, 0.7))
    cyl('Stool', (-0.28, 0.62, 0), (-0.28, 0.62, 0.44), 0.04, frame); cyl('StoolTop', (-0.28, 0.62, 0.44), (-0.28, 0.62, 0.47), 0.17, frame, seg=24)
    t = lathe('Toilet', [(0.0, 0.0), (0.16, 0.0), (0.2, 0.38), (0.22, 0.42), (0.18, 0.42), (0.16, 0.3)], mat('ToiletSteel', (0.7, 0.72, 0.74), 0.2, 1.0))
    t.location = (0.0, 1.25, 0)
    box('CellWindow', (0, 1.5, 2.15), (0.6, 0.02, 0.35), emit_mat('CellWinGlow', (0.75, 0.85, 1.0), 2.0))
    for x in (-0.2, 0, 0.2): cyl('WinBar', (x, 1.48, 1.97), (x, 1.48, 2.33), 0.01, steel)
    lamp = box('CellLamp', (0, 0.0, H - 0.04), (0.35, 0.35, 0.04), emit_mat('CellLampGlow', (1.0, 0.95, 0.85), 3.0))
    # corridor
    box('CorrWall', (0, -3.7, H / 2), (6.0, 0.1, H), block)
    em = plane('CorrEmblem', (0.4, -3.64, 1.6), 0.9, 0.9, img_mat('EmblemTex2', tex_path('emblem.png'), 0.45, alpha=True), normal='+Y')
    for sx in (-1, 1): box('NeighbourWall', (sx * 1.15 + sx * 1.6, -0.8, H / 2), (0.1, 1.5, H), block)
    world_color((0.5, 0.52, 0.55), 0.08)
    area('CellKey', (0.0, 0.0, H - 0.1), (0, 0, 0), 70, 0.6, (1.0, 0.95, 0.85))
    area('CorrLight', (0, -2.6, H - 0.1), (0, -2.6, 0), 70, 1.5, (0.92, 0.95, 1.0))
    area('CellFill', (0.0, -3.4, 1.8), (0, 0.3, 1.0), 35, 2.5, (0.9, 0.93, 1.0))
    sub_poster((0.55, 1.495, 1.55), '-Y', 0.55); sub_poster((-1.3, -3.645, 1.55), '+Y', 0.7); sub_poster((1.095, -0.75, 1.65), '-X', 0.5)
    return dict(door=door, cot=Vector((cx, cy, 0.525)), desk=Vector((-0.85, 0.6, 0.76)), stool=Vector((-0.28, 0.62, 0.47)), H=H)



def rubber_stamp(name='Stamp'):
    """wooden knob handle + block + red rubber face; origin at the rubber face centre, handle up (+Z)"""
    w = wood_mat('StampWood', (0.45, 0.25, 0.1), (0.32, 0.16, 0.06), scale=5, rough=0.35)
    blk = box(name + 'Block', (0, 0, 0.022), (0.075, 0.045, 0.03), w, bevel=0.004)
    rub = box(name + 'Rubber', (0, 0, 0.004), (0.072, 0.042, 0.008), mat('StampRubber', (0.6, 0.05, 0.05), 0.7))
    neck = cyl(name + 'Neck', (0, 0, 0.037), (0, 0, 0.075), 0.011, w)
    knob = sphere(name + 'Knob', (0, 0, 0.088), 0.022, w, scale=(1, 1, 0.85))
    root = bpy.data.objects.new(name, None); link(root)
    for p in (blk, rub, neck, knob): parent_keep(p, root)
    return root


def crumpled_paper(name='Crumpled', r=0.045):
    m = mat('CrumpledPaper', (0.9, 0.89, 0.84), 0.85)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r); o = bpy.context.object; o.name = name
    d = o.modifiers.new('C', 'DISPLACE'); tx = bpy.data.textures.new('crumple', 'VORONOI'); tx.noise_scale = 0.02; d.texture = tx; d.strength = 0.018
    o.data.materials.append(m)
    return o


def moth(name='Moth'):
    """small grey moth: body + two wings hinged on the body (flap by rotating 'MothWingL/R' about local Y)"""
    m = noise_mat('MothWing', (0.42, 0.38, 0.32), (0.55, 0.5, 0.42), scale=40, rough=0.9, bump=0.2)
    body = sphere(name, (0, 0, 0), 0.006, mat('MothBody', (0.3, 0.26, 0.2), 0.9), scale=(1, 2.6, 1))
    wings = []
    for sx in (-1, 1):
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((0, 0.008, 0), (sx * 0.028, 0.012, 0), (sx * 0.03, -0.012, 0), (0, -0.01, 0))]
        bm.faces.new(vs if sx > 0 else list(reversed(vs))); me = bpy.data.meshes.new(name + 'Wing'); bm.to_mesh(me); bm.free(); me.materials.append(m)
        w = bpy.data.objects.new(name + ('WingL' if sx > 0 else 'WingR'), me); link(w); w.parent = body; wings.append(w)
    return body, wings


def pocket_lining(name='Pocket'):
    """white pocket lining pulled inside out: a soft flat pouch hanging down (origin at its top edge)"""
    bm = bmesh.new()
    prof = [(-0.055, 0.0), (0.055, 0.0), (0.06, -0.09), (0.035, -0.15), (-0.035, -0.15), (-0.06, -0.09)]
    vs = [bm.verts.new((x, 0, z)) for x, z in prof]; bm.faces.new(vs)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    so = o.modifiers.new('S', 'SOLIDIFY'); so.thickness = 0.012; so.offset = 0
    sub = o.modifiers.new('Sub', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
    o.data.materials.append(mat('PocketWhite', (0.88, 0.87, 0.82), 0.9))
    return o


# ------------------------------------------------------------------ subscribe buttons hidden around the sets (running gag)
def _sub_tex():
    p_ = tex_path('subscribe.png')
    if not os.path.exists(p_): TX.sign(p_, 'SUBSCRIBE', (215, 20, 20, 255), (255, 255, 255, 255), W=1400, H=380, radius=120, size=190)
    if 'SubPosterMat' not in bpy.data.materials:
        m = img_mat('SubPosterMat', p_, 0.4, alpha=True, emission=0.35); m.name = 'SubPosterMat'
    return bpy.data.materials['SubPosterMat']


def sub_poster(c, normal, w=0.7, name='SubPoster'):
    """flat SUBSCRIBE button on a wall (normal: '-Y', '+Y', '+X', '-X')"""
    return plane(name, c, w, w * 380 / 1400, _sub_tex(), normal=normal)


def sub_sign(loc, yaw, s=0.55, name='SubSign'):
    """small standing SUBSCRIBE button on two legs (front faces local -Y)"""
    b = box(name, (0, 0, 0.62 * s / 0.55 + 0.26 * s), (1.9 * s, 0.12 * s, 0.52 * s), mat('SubRed2', (0.75, 0.02, 0.02), 0.35), bevel=0.04 * s)
    f = plane(name + 'Face', (0, -0.062 * s, 0.62 * s / 0.55 + 0.26 * s), 1.86 * s, 0.5 * s, _sub_tex(), normal='-Y')
    legs = [cyl(name + 'Leg', (sx * 0.6 * s, 0, 0), (sx * 0.6 * s, 0, 0.62 * s / 0.55), 0.03 * s / 0.55 * 0.6, mat('SubLegM2', (0.2, 0.2, 0.2), 0.4, 0.6)) for sx in (-1, 1)]
    root = group(name + 'Root', [b, f] + legs)
    root.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    return root
